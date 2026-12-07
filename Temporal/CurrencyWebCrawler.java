/*
https://www.1point3acres.com/interview/thread/1150707
Write a web crawler that can fetch current exchange rates from multiple currency websites. The crawler should support multithreading using ThreadPoolExecutor for thread management.
 Implement the code and provide test cases.
 */

/*
 Design (say this before coding)
 ------------------------------
 Shape: fan-out, wait for all, with one deadline. Each website is one task on a ThreadPoolExecutor.
 The caller collects every result until a single deadline; slow sites are cancelled, failed sites are
 reported, and the rates from the sites that answered are combined.

 Decisions
  1. One task per website. Fetching is I/O-bound, so the pool can have more threads than cores
     (sizing: N_cpu * (1 + wait/compute)); here it is simply a fixed number of fetch threads.
  2. ThreadPoolExecutor configured explicitly: fixed size, BOUNDED queue, named threads,
     AbortPolicy. A rejected source is reported as an error. CallerRunsPolicy is wrong here,
     because it would run the fetch on the caller's thread and ignore the deadline.
  3. One deadline for the whole crawl (not per get()), so 10 slow sites can't add up to 10 x timeout.
     On the deadline: future.cancel(true) interrupts the fetch thread, and the site is reported as timed out.
  4. One site failing never fails the crawl: each error is recorded per source.
  5. Combine with the MEDIAN per currency, so one site serving a bad number can't skew the answer.
     Invalid values (<= 0) are dropped at parse time.
  6. Retries are bounded (maxAttempts) with backoff, inside the task. The sleep is interruptible, so
     cancel(true) also stops a task that is waiting to retry.
  7. No shared mutable state between tasks: each task returns its own map, and only the calling thread
     merges them. The crawler can therefore be used by many threads at once.

 Follow-ups to mention
  - Politeness: a per-host rate limit (token bucket) and a User-Agent; respect robots.txt.
  - Caching: rates change slowly, so cache per (source, base) with a TTL. If 50 callers ask at once, run the
    fetch once and let them share it (single-flight: putIfAbsent + CompletableFuture, see FetcherDownload).
  - Virtual threads (Java 21+): Executors.newVirtualThreadPerTaskExecutor() removes pool sizing
    for blocking I/O; the prompt asks for ThreadPoolExecutor, so that is what's used here.
  - Real HTML scraping needs a parser (jsoup); the JSON parser here is deliberately minimal.

 Run:  java Temporal/CurrencyWebCrawler.java          (offline tests)
       java Temporal/CurrencyWebCrawler.java live     (also fetches two public rate APIs)
 */

import java.math.BigDecimal;
import java.math.MathContext;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

// ---------------------------------------------------------------- the model

// One currency website. Implementations must be thread-safe; tests pass in fakes.
interface RateSource {
    String name();

    // Rates for 1 unit of `base`, e.g. base=USD -> {EUR=0.92, GBP=0.79}. Throws on any failure.
    Map<String, BigDecimal> fetch(String base) throws Exception;
}

// What one crawl produced. Immutable, so it's safe to hand to any thread.
record CrawlResult(String base,
                   Map<String, BigDecimal> rates,          // currency -> median across sources
                   Map<String, Integer> sourceCount,       // currency -> how many sources reported it
                   List<String> succeeded,                 // sources that answered
                   Map<String, String> errors) {           // source -> why it didn't count
}

// ---------------------------------------------------------------- the crawler

static final class CurrencyCrawler implements AutoCloseable {
    private final ThreadPoolExecutor pool;
    private final int maxAttempts;
    private final Duration retryBackoff;

    CurrencyCrawler(int threads, int queueCapacity, int maxAttempts, Duration retryBackoff) {
        if (threads < 1 || queueCapacity < 1 || maxAttempts < 1) throw new IllegalArgumentException();
        AtomicInteger seq = new AtomicInteger();
        this.pool = new ThreadPoolExecutor(
                threads, threads,                              // fixed size: core == max
                0L, TimeUnit.MILLISECONDS,
                new ArrayBlockingQueue<>(queueCapacity),       // bounded: backpressure, no memory blow-up
                r -> {
                    Thread t = new Thread(r, "rate-fetch-" + seq.incrementAndGet());
                    t.setDaemon(true);                         // a stuck site can't keep the JVM alive
                    return t;
                },
                new ThreadPoolExecutor.AbortPolicy());         // reject -> reported per source, never caller-runs
        this.maxAttempts = maxAttempts;
        this.retryBackoff = retryBackoff;
    }

    CurrencyCrawler(int threads) {
        this(threads, 100, 2, Duration.ofMillis(100));
    }

    CrawlResult crawl(String base, List<RateSource> sources, Duration timeout) throws InterruptedException {
        String b = base.toUpperCase(Locale.ROOT);
        long deadline = System.nanoTime() + timeout.toNanos();     // ONE deadline for the whole crawl

        Map<String, String> errors = new LinkedHashMap<>();
        Map<RateSource, Future<Map<String, BigDecimal>>> futures = new LinkedHashMap<>();

        // 1. Fan out: one task per website.
        for (RateSource s : sources) {
            try {
                futures.put(s, pool.submit(() -> fetchWithRetry(s, b)));
            } catch (RejectedExecutionException e) {
                errors.put(s.name(), pool.isShutdown() ? "rejected: crawler closed" : "rejected: crawler overloaded");
            }
        }

        // 2. Collect until the deadline. Only this thread touches these maps.
        List<String> succeeded = new ArrayList<>();
        Map<String, List<BigDecimal>> byCurrency = new TreeMap<>();
        try {
            for (Map.Entry<RateSource, Future<Map<String, BigDecimal>>> e : futures.entrySet()) {
                String name = e.getKey().name();
                Future<Map<String, BigDecimal>> f = e.getValue();
                long left = deadline - System.nanoTime();
                try {
                    Map<String, BigDecimal> rates = f.get(Math.max(left, 0), TimeUnit.NANOSECONDS);
                    succeeded.add(name);
                    rates.forEach((cur, rate) -> byCurrency.computeIfAbsent(cur, k -> new ArrayList<>()).add(rate));
                } catch (TimeoutException te) {
                    f.cancel(true);                                // interrupt the slow fetch
                    errors.put(name, "timed out");
                } catch (ExecutionException ee) {
                    Throwable c = ee.getCause();
                    errors.put(name, c.getClass().getSimpleName() + ": " + c.getMessage());
                } catch (CancellationException ce) {
                    errors.put(name, "cancelled");
                }
            }
        } finally {
            // Interrupted, or anything else unexpected: don't leave fetches running.
            for (Future<?> f : futures.values()) f.cancel(true);  // no-op on finished futures
        }

        // 3. Combine: median per currency.
        Map<String, BigDecimal> rates = new TreeMap<>();
        Map<String, Integer> counts = new TreeMap<>();
        byCurrency.forEach((cur, list) -> {
            rates.put(cur, median(list));
            counts.put(cur, list.size());
        });
        return new CrawlResult(b, Collections.unmodifiableMap(rates), Collections.unmodifiableMap(counts),
                List.copyOf(succeeded), Collections.unmodifiableMap(errors));
    }

    private Map<String, BigDecimal> fetchWithRetry(RateSource s, String base) throws Exception {
        Exception last = null;
        for (int attempt = 1; attempt <= maxAttempts; attempt++) {
            if (Thread.currentThread().isInterrupted()) throw new InterruptedException("cancelled");
            try {
                return validate(s.fetch(base), base);
            } catch (InterruptedException ie) {
                throw ie;                                          // cancelled: never retry
            } catch (Exception ex) {
                last = ex;
                if (attempt < maxAttempts) Thread.sleep(retryBackoff.multipliedBy(attempt));  // interruptible
            }
        }
        throw last;
    }

    // Drop the base itself, non-positive values, and malformed currency codes.
    private static Map<String, BigDecimal> validate(Map<String, BigDecimal> raw, String base) {
        if (raw == null) throw new IllegalStateException("no rates");
        Map<String, BigDecimal> ok = new HashMap<>();
        raw.forEach((cur, rate) -> {
            if (cur == null || rate == null) return;
            String c = cur.toUpperCase(Locale.ROOT);
            if (c.matches("[A-Z]{3}") && !c.equals(base) && rate.signum() > 0) ok.put(c, rate);
        });
        if (ok.isEmpty()) throw new IllegalStateException("no valid rates");
        return ok;
    }

    static BigDecimal median(List<BigDecimal> values) {
        List<BigDecimal> v = new ArrayList<>(values);
        Collections.sort(v);
        int n = v.size(), mid = n / 2;
        return n % 2 == 1 ? v.get(mid)
                : v.get(mid - 1).add(v.get(mid)).divide(BigDecimal.valueOf(2), MathContext.DECIMAL64);
    }

    int poolSize() { return pool.getMaximumPoolSize(); }

    @Override
    public void close() {
        pool.shutdownNow();                                        // fetches are cancellable; don't wait on slow sites
    }
}

// ---------------------------------------------------------------- a real website source

// Fetches a JSON endpoint over HTTP. URL template: "{base}" is replaced with the base currency.
static final class HttpRateSource implements RateSource {
    private static final HttpClient CLIENT = HttpClient.newBuilder()       // thread-safe, shared
            .connectTimeout(Duration.ofSeconds(3))
            .followRedirects(HttpClient.Redirect.NORMAL)
            .build();

    private final String name;
    private final String urlTemplate;
    private final Duration requestTimeout;

    HttpRateSource(String name, String urlTemplate, Duration requestTimeout) {
        this.name = name;
        this.urlTemplate = urlTemplate;
        this.requestTimeout = requestTimeout;
    }

    @Override public String name() { return name; }

    @Override
    public Map<String, BigDecimal> fetch(String base) throws Exception {
        HttpRequest req = HttpRequest.newBuilder(URI.create(urlTemplate.replace("{base}", base)))
                .timeout(requestTimeout)
                .header("Accept", "application/json")
                .header("User-Agent", "rate-crawler/1.0")
                .GET().build();
        HttpResponse<String> resp = CLIENT.send(req, HttpResponse.BodyHandlers.ofString());  // interruptible
        if (resp.statusCode() != 200) throw new IllegalStateException("HTTP " + resp.statusCode());
        return RatesJson.parse(resp.body());
    }
}

// Minimal parser for the common shape {"...": ..., "rates": {"EUR": 0.92, "GBP": 0.79}}.
// Not a general JSON parser: it reads the flat object that follows "rates".
static final class RatesJson {
    private static final Pattern RATES_OBJ = Pattern.compile("\"rates\"\\s*:\\s*\\{([^{}]*)}");
    private static final Pattern PAIR = Pattern.compile("\"([A-Za-z]{3})\"\\s*:\\s*(-?\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?)");

    static Map<String, BigDecimal> parse(String json) {
        Matcher obj = RATES_OBJ.matcher(json);
        if (!obj.find()) throw new IllegalArgumentException("no \"rates\" object");
        Map<String, BigDecimal> out = new HashMap<>();
        Matcher m = PAIR.matcher(obj.group(1));
        while (m.find()) out.put(m.group(1).toUpperCase(Locale.ROOT), new BigDecimal(m.group(2)));
        return out;
    }
}

// ---------------------------------------------------------------- tests

static final Duration LONG = Duration.ofSeconds(5);

static void check(boolean cond, String msg) {
    if (!cond) throw new AssertionError(msg);
}

static BigDecimal bd(String s) { return new BigDecimal(s); }

// A fake website: returns fixed rates, or runs a custom behaviour.
record FakeSource(String name, Callable<Map<String, BigDecimal>> body) implements RateSource {
    static FakeSource fixed(String name, Map<String, BigDecimal> rates) {
        return new FakeSource(name, () -> rates);
    }
    static FakeSource failing(String name, String msg) {
        return new FakeSource(name, () -> { throw new IllegalStateException(msg); });
    }
    @Override public Map<String, BigDecimal> fetch(String base) throws Exception { return body.call(); }
}

// 3 sites -> median per currency; a currency only one site knows is still reported.
static void mediansAcrossSources() throws Exception {
    try (CurrencyCrawler c = new CurrencyCrawler(4)) {
        CrawlResult r = c.crawl("usd", List.of(
                FakeSource.fixed("a", Map.of("EUR", bd("0.90"), "GBP", bd("0.78"))),
                FakeSource.fixed("b", Map.of("EUR", bd("0.92"), "GBP", bd("0.80"), "JPY", bd("150.1"))),
                FakeSource.fixed("c", Map.of("EUR", bd("5.00"), "GBP", bd("0.79")))   // c is wrong about EUR
        ), LONG);
        check(r.base().equals("USD"), "base is normalised");
        check(r.rates().get("EUR").compareTo(bd("0.92")) == 0, "median ignores the outlier, got " + r.rates().get("EUR"));
        check(r.rates().get("GBP").compareTo(bd("0.79")) == 0, "GBP median");
        check(r.rates().get("JPY").compareTo(bd("150.1")) == 0, "single-source currency kept");
        check(r.sourceCount().get("EUR") == 3 && r.sourceCount().get("JPY") == 1, "counts");
        check(r.succeeded().size() == 3 && r.errors().isEmpty(), "all succeeded");
    }
}

// Even number of sources -> average of the two middle values.
static void evenMedian() {
    check(CurrencyCrawler.median(List.of(bd("1"), bd("4"), bd("2"), bd("3"))).compareTo(bd("2.5")) == 0, "even median");
}

// Proves the fetches really run in parallel, without timing: every fetch waits until ALL N have
// started. Run one at a time, the first would wait forever and the crawl would time out.
static void fetchesRunInParallel() throws Exception {
    int n = 5;
    CountDownLatch allStarted = new CountDownLatch(n);
    List<RateSource> sources = new ArrayList<>();
    for (int i = 0; i < n; i++) {
        sources.add(new FakeSource("s" + i, () -> {
            allStarted.countDown();
            if (!allStarted.await(2, TimeUnit.SECONDS)) throw new IllegalStateException("not parallel");
            return Map.of("EUR", bd("0.9"));
        }));
    }
    try (CurrencyCrawler c = new CurrencyCrawler(n)) {
        CrawlResult r = c.crawl("USD", sources, LONG);
        check(r.succeeded().size() == n, "all " + n + " ran together, errors=" + r.errors());
    }
}

// More sites than threads: never more than poolSize fetches at once, and all still finish.
static void poolBoundsConcurrency() throws Exception {
    AtomicInteger running = new AtomicInteger(), maxSeen = new AtomicInteger();
    List<RateSource> sources = new ArrayList<>();
    for (int i = 0; i < 12; i++) {
        sources.add(new FakeSource("s" + i, () -> {
            maxSeen.accumulateAndGet(running.incrementAndGet(), Math::max);
            Thread.sleep(30);
            running.decrementAndGet();
            return Map.of("EUR", bd("0.9"));
        }));
    }
    try (CurrencyCrawler c = new CurrencyCrawler(3)) {
        CrawlResult r = c.crawl("USD", sources, LONG);
        check(r.succeeded().size() == 12, "all 12 done");
        check(maxSeen.get() <= 3, "at most 3 at once, saw " + maxSeen.get());
        check(maxSeen.get() >= 2, "should overlap at all, saw " + maxSeen.get());
    }
}

// One site failing doesn't fail the crawl; the error says which site and why.
static void oneFailureIsIsolated() throws Exception {
    try (CurrencyCrawler c = new CurrencyCrawler(4, 100, 1, Duration.ZERO)) {
        CrawlResult r = c.crawl("USD", List.of(
                FakeSource.fixed("good", Map.of("EUR", bd("0.9"))),
                FakeSource.failing("down", "HTTP 503")), LONG);
        check(r.succeeded().equals(List.of("good")), "good succeeded");
        check(r.errors().get("down").contains("HTTP 503"), "error recorded: " + r.errors());
        check(r.rates().get("EUR").compareTo(bd("0.9")) == 0, "rates from the good site");
    }
}

// A slow site is cut off at the deadline: the crawl returns on time, and the fetch is interrupted.
static void slowSourceTimesOutAndIsCancelled() throws Exception {
    CountDownLatch interrupted = new CountDownLatch(1);
    RateSource slow = new FakeSource("slow", () -> {
        try { Thread.sleep(10_000); }
        catch (InterruptedException e) { interrupted.countDown(); throw e; }
        return Map.of("EUR", bd("0.9"));
    });
    try (CurrencyCrawler c = new CurrencyCrawler(4)) {
        long t0 = System.nanoTime();
        CrawlResult r = c.crawl("USD", List.of(slow, FakeSource.fixed("fast", Map.of("EUR", bd("0.91")))),
                Duration.ofMillis(200));
        long ms = (System.nanoTime() - t0) / 1_000_000;
        check(ms < 1_000, "crawl should return near the 200 ms deadline, took " + ms + " ms");
        check("timed out".equals(r.errors().get("slow")), "slow reported: " + r.errors());
        check(r.succeeded().equals(List.of("fast")), "fast still counted");
        check(interrupted.await(1, TimeUnit.SECONDS), "slow fetch thread was interrupted");
    }
}

// The deadline is shared: 3 slow sites with a 300 ms budget take ~300 ms in total, not 900 ms.
static void oneDeadlineForWholeCrawl() throws Exception {
    List<RateSource> sources = new ArrayList<>();
    for (int i = 0; i < 3; i++) sources.add(new FakeSource("slow" + i, () -> { Thread.sleep(5_000); return Map.of(); }));
    try (CurrencyCrawler c = new CurrencyCrawler(3)) {
        long t0 = System.nanoTime();
        CrawlResult r = c.crawl("USD", sources, Duration.ofMillis(300));
        long ms = (System.nanoTime() - t0) / 1_000_000;
        check(ms < 800, "one shared deadline, took " + ms + " ms");
        check(r.errors().size() == 3 && r.rates().isEmpty(), "all timed out");
    }
}

// A flaky site that fails once is retried and counted.
static void flakySourceIsRetried() throws Exception {
    AtomicInteger calls = new AtomicInteger();
    RateSource flaky = new FakeSource("flaky", () -> {
        if (calls.incrementAndGet() == 1) throw new IllegalStateException("blip");
        return Map.of("EUR", bd("0.9"));
    });
    try (CurrencyCrawler c = new CurrencyCrawler(2, 10, 3, Duration.ofMillis(10))) {
        CrawlResult r = c.crawl("USD", List.of(flaky), LONG);
        check(r.succeeded().equals(List.of("flaky")), "succeeded on retry: " + r.errors());
        check(calls.get() == 2, "exactly one retry, calls=" + calls.get());
    }
}

// Retries are bounded: a site that always fails is tried maxAttempts times, then reported.
static void retriesAreBounded() throws Exception {
    AtomicInteger calls = new AtomicInteger();
    RateSource broken = new FakeSource("broken", () -> { calls.incrementAndGet(); throw new IllegalStateException("down"); });
    try (CurrencyCrawler c = new CurrencyCrawler(2, 10, 3, Duration.ofMillis(5))) {
        CrawlResult r = c.crawl("USD", List.of(broken), LONG);
        check(calls.get() == 3, "3 attempts, got " + calls.get());
        check(r.errors().containsKey("broken") && r.rates().isEmpty(), "reported as failed");
    }
}

// Bad data is dropped: zero, negative, bad codes, the base itself. A site with nothing valid is an error.
static void invalidRatesAreDropped() throws Exception {
    Map<String, BigDecimal> messy = new HashMap<>();
    messy.put("EUR", bd("0.9"));
    messy.put("GBP", bd("0"));
    messy.put("JPY", bd("-150"));
    messy.put("US", bd("1"));
    messy.put("USD", bd("1"));
    try (CurrencyCrawler c = new CurrencyCrawler(2, 10, 1, Duration.ZERO)) {
        CrawlResult r = c.crawl("USD", List.of(
                FakeSource.fixed("messy", messy),
                FakeSource.fixed("junk", Map.of("GBP", bd("-1")))), LONG);
        check(r.rates().keySet().equals(Set.of("EUR")), "only EUR survives, got " + r.rates());
        check(r.errors().get("junk").contains("no valid rates"), "all-invalid site is an error");
    }
}

// Every site down -> empty rates, one error per site, no exception.
static void allSourcesFail() throws Exception {
    try (CurrencyCrawler c = new CurrencyCrawler(2, 10, 1, Duration.ZERO)) {
        CrawlResult r = c.crawl("USD", List.of(FakeSource.failing("a", "x"), FakeSource.failing("b", "y")), LONG);
        check(r.rates().isEmpty() && r.succeeded().isEmpty() && r.errors().size() == 2, "all failed: " + r);
    }
}

// Queue full -> the extra sites are reported as rejected; the crawl doesn't throw or block.
static void overloadIsReportedNotThrown() throws Exception {
    CountDownLatch release = new CountDownLatch(1);
    List<RateSource> sources = new ArrayList<>();
    for (int i = 0; i < 5; i++) sources.add(new FakeSource("s" + i, () -> { release.await(); return Map.of("EUR", bd("0.9")); }));
    try (CurrencyCrawler c = new CurrencyCrawler(1, 2, 1, Duration.ZERO)) {   // 1 running + 2 queued
        Thread releaser = Thread.ofVirtual().start(() -> {
            try { Thread.sleep(100); } catch (InterruptedException ignored) { }
            release.countDown();
        });
        CrawlResult r = c.crawl("USD", sources, LONG);
        releaser.join();
        check(r.succeeded().size() == 3, "3 accepted and finished, got " + r.succeeded());
        check(r.errors().size() == 2 && r.errors().values().stream().allMatch(e -> e.contains("overloaded")),
                "2 rejected: " + r.errors());
    }
}

// One crawler shared by many threads: each crawl gets its own, correct result.
static void concurrentCrawlsAreIndependent() throws Exception {
    try (CurrencyCrawler c = new CurrencyCrawler(8);
         ExecutorService callers = Executors.newFixedThreadPool(10)) {
        List<Future<CrawlResult>> results = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            BigDecimal v = BigDecimal.valueOf(i + 1);
            results.add(callers.submit(() -> c.crawl("USD", List.of(
                    FakeSource.fixed("a", Map.of("EUR", v)),
                    FakeSource.fixed("b", Map.of("EUR", v))), LONG)));
        }
        for (int i = 0; i < 20; i++) {
            BigDecimal got = results.get(i).get().rates().get("EUR");
            check(got.compareTo(BigDecimal.valueOf(i + 1)) == 0, "crawl " + i + " got " + got);
        }
    }
}

// Interrupting the caller stops the crawl and cancels its fetches.
static void interruptingCallerCancelsFetches() throws Exception {
    CountDownLatch started = new CountDownLatch(1), cancelled = new CountDownLatch(1);
    RateSource hang = new FakeSource("hang", () -> {
        started.countDown();
        try { Thread.sleep(10_000); } catch (InterruptedException e) { cancelled.countDown(); throw e; }
        return Map.of();
    });
    try (CurrencyCrawler c = new CurrencyCrawler(2)) {
        AtomicBoolean callerSawInterrupt = new AtomicBoolean();
        Thread caller = new Thread(() -> {
            try { c.crawl("USD", List.of(hang), LONG); }
            catch (InterruptedException e) { callerSawInterrupt.set(true); }
        });
        caller.start();
        check(started.await(2, TimeUnit.SECONDS), "fetch started");
        caller.interrupt();
        caller.join(1_000);
        check(!caller.isAlive() && callerSawInterrupt.get(), "caller left with InterruptedException");
        check(cancelled.await(1, TimeUnit.SECONDS), "its fetch was cancelled");
    }
}

// After close(), crawls report every site as rejected instead of hanging.
static void closedCrawlerRejects() throws Exception {
    CurrencyCrawler c = new CurrencyCrawler(2);
    c.close();
    CrawlResult r = c.crawl("USD", List.of(FakeSource.fixed("a", Map.of("EUR", bd("0.9")))), LONG);
    check(r.errors().get("a").contains("closed"), "closed: " + r.errors());
}

// The JSON parser reads the two common public-API shapes.
static void parsesRatesJson() {
    String erApi = "{\"result\":\"success\",\"base_code\":\"USD\",\"rates\":{\"USD\":1,\"EUR\":0.9213,\"JPY\":151.2,\"BTC\":1.5e-5}}";
    Map<String, BigDecimal> m = RatesJson.parse(erApi);
    check(m.get("EUR").compareTo(bd("0.9213")) == 0 && m.get("JPY").compareTo(bd("151.2")) == 0, "er-api shape: " + m);
    check(m.get("BTC").compareTo(bd("0.000015")) == 0, "scientific notation");
    String frankfurter = "{\"amount\":1.0,\"base\":\"USD\",\"date\":\"2026-12-02\",\"rates\":{\"EUR\":0.92,\"GBP\":0.79}}";
    check(RatesJson.parse(frankfurter).keySet().equals(Set.of("EUR", "GBP")), "frankfurter shape");
    try { RatesJson.parse("<html>maintenance</html>"); check(false, "should reject non-rates body"); }
    catch (IllegalArgumentException expected) { }
}

void main(String[] args) throws Exception {
    record Test(String name, Callable<?> body) {}
    List<Test> tests = List.of(
            new Test("mediansAcrossSources", () -> { mediansAcrossSources(); return null; }),
            new Test("evenMedian", () -> { evenMedian(); return null; }),
            new Test("fetchesRunInParallel", () -> { fetchesRunInParallel(); return null; }),
            new Test("poolBoundsConcurrency", () -> { poolBoundsConcurrency(); return null; }),
            new Test("oneFailureIsIsolated", () -> { oneFailureIsIsolated(); return null; }),
            new Test("slowSourceTimesOutAndIsCancelled", () -> { slowSourceTimesOutAndIsCancelled(); return null; }),
            new Test("oneDeadlineForWholeCrawl", () -> { oneDeadlineForWholeCrawl(); return null; }),
            new Test("flakySourceIsRetried", () -> { flakySourceIsRetried(); return null; }),
            new Test("retriesAreBounded", () -> { retriesAreBounded(); return null; }),
            new Test("invalidRatesAreDropped", () -> { invalidRatesAreDropped(); return null; }),
            new Test("allSourcesFail", () -> { allSourcesFail(); return null; }),
            new Test("overloadIsReportedNotThrown", () -> { overloadIsReportedNotThrown(); return null; }),
            new Test("concurrentCrawlsAreIndependent", () -> { concurrentCrawlsAreIndependent(); return null; }),
            new Test("interruptingCallerCancelsFetches", () -> { interruptingCallerCancelsFetches(); return null; }),
            new Test("closedCrawlerRejects", () -> { closedCrawlerRejects(); return null; }),
            new Test("parsesRatesJson", () -> { parsesRatesJson(); return null; }));

    int runs = args.length > 0 && args[0].matches("\\d+") ? Integer.parseInt(args[0]) : 1;
    int failed = 0;
    for (int run = 1; run <= runs; run++) {
        for (Test t : tests) {
            try {
                t.body().call();
                if (runs == 1) System.out.println("PASS " + t.name());
            } catch (Throwable e) {
                failed++;
                System.out.println("FAIL " + t.name() + " (run " + run + "): " + e);
            }
        }
    }
    System.out.println(failed == 0 ? "All " + tests.size() + " tests passed x" + runs : failed + " failure(s)");

    if (List.of(args).contains("live")) {
        System.out.println("\nLive crawl (USD):");
        try (CurrencyCrawler c = new CurrencyCrawler(4)) {
            CrawlResult r = c.crawl("USD", List.of(
                    new HttpRateSource("open.er-api.com", "https://open.er-api.com/v6/latest/{base}", Duration.ofSeconds(4)),
                    new HttpRateSource("frankfurter", "https://api.frankfurter.dev/v1/latest?base={base}", Duration.ofSeconds(4))),
                    Duration.ofSeconds(6));
            System.out.println("succeeded=" + r.succeeded() + " errors=" + r.errors());
            for (String cur : List.of("EUR", "GBP", "JPY", "INR"))
                System.out.println("  " + cur + " = " + r.rates().get(cur) + "  (from " + r.sourceCount().get(cur) + " sources)");
        }
    }
    if (failed > 0) System.exit(1);
}
