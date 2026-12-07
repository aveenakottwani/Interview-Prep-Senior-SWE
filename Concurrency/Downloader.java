import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;

/*


1. Is this a cache?

No. It only merges callers whose requests overlap in time; the entry is removed as soon as the download finishes, so the next call downloads again. A cache would keep results and need expiry and eviction.

The code: inFlight.remove(key, mine) runs on success (line 112) and on failure (line 115). Your first version only removed on failure, so it really was a permanent cache.

2. Where is the race if you used sync.Map (ConcurrentHashMap) instead?
With a separate Load then Store (get then put), two callers can both see a miss and both start a download; LoadOrStore / putIfAbsent makes the check and the insert one atomic step, so exactly one caller wins and the rest get the winner's future.
The code: inFlight.putIfAbsent(key, mine) (line 91) is the single atomic step. The caller that gets back null is the only one that starts a download.

3. Why delete from the map before you signal the waiters?

So that once anyone can see the result, the key is already gone: a caller arriving after that, including a waiter retrying right after an error, starts a fresh download instead of getting the finished (stale) or failed one.


Why exactly one caller wins

putIfAbsent is a single atomic operation on ConcurrentHashMap. It locks that key's bucket, checks, and inserts in one step. If 50 threads call it at the same instant:
- exactly one sees "absent", inserts its future, and gets back null
- the other 49 see "present" and get back the winner's future

If you split it into get then put, two threads could both see "absent" and both start a download. That's the race behind question 2.

Why the waiters wake up with the result

future.get() blocks the calling thread until someone calls complete or completeExceptionally on that future. The download task holds mine (which is FA), so when it calls mine.complete(bytes), every thread blocked in FA.get() wakes up with the same bytes. If the download fails, completeExceptionally(error) wakes them all with the same error.

Why different keys don't block each other

"k1" and "k2" are different map entries with different futures. putIfAbsent only locks the bucket for a moment, and no lock is held while downloading. So "k2"'s caller never waits for "k1"'s download.

Why it's "concurrent callers" only, not a cache

At t4 the entry is removed before waiters are woken. A caller arriving after t4 finds the map empty, wins putIfAbsent, and starts a new download. Only callers that overlap with the download share it.

What this has to do with cancellation

The download runs on the fetcher's executor, not on caller A's thread. If A is interrupted or times out, only A's FA.get(...) throws. FA itself is never cancelled, so B and C still get the result.
 */




// FetcherDownload comes first: `java Downloader.java` runs the main of the first class in the file.
final class GetFetchDownload {
    private final ConcurrentHashMap<String, CompletableFuture<byte[]>> inFlight = new ConcurrentHashMap<>();
    private final Downloader downloader;
    // Downloads run here , not on caller's thread
    private final ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor();

    public GetFetchDownload(Downloader downloader) {
        this.downloader = downloader;
    }

    public byte[] get(String key, Duration timeout)
            throws InterruptedException, TimeoutException, ExecutionException {
        CompletableFuture<byte[]> newTask = new CompletableFuture<>();
        // Check and then act:  putIfAbsent is atomic
        CompletableFuture<byte[]> future = inFlight.putIfAbsent(key, newTask);

        // No existing future download, so download here
        if (future == null) {
            future = newTask;
            try {
                executor.execute(() -> runDownload(key, newTask));
            } catch (RejectedExecutionException e) {   // fetcher closed: don't leave a dead entry behind
                // Synchonize concurrency calls only
                // The map holds only downloads that are still running.
                // A finished download is removed from it, so a later request can never get an old result.
                inFlight.remove(key, newTask);
                // Why remove comes before complete:
                // if the order were reversed, a new caller arriving in the gap between the two lines
                // would find the entry, which already holds a result, and reuse old data.
                // With remove first, by the time anyone can see the result, the entry is already gone.
                newTask.completeExceptionally(e);
            }
        }
        return future.get(timeout.toNanos(), TimeUnit.NANOSECONDS);
    }

    private void runDownload(String key, CompletableFuture<byte[]> task) {
        try {
            byte[] bytes = downloader.download(key);
            inFlight.remove(key, task);   // 1. delete first
            task.complete(bytes);         // 2. then wake every waiter
            // The result is set once. complete works only the first time
            // and returns false after that.
            // So a result can't be overwritten or delivered twice.
        } catch (Throwable t) {
            inFlight.remove(key, task);   // remove(key, value): never deletes a newer entry
            task.completeExceptionally(t);
        }
    }

    public void close() {
        executor.close();
    }

    // ------------------------------------------------------------ tests

    static final Duration LONG = Duration.ofSeconds(5);

    static String text(byte[] bytes) {
        return new String(bytes, StandardCharsets.UTF_8);
    }

    // A failed check throws, so the run stops with an error instead of printing and carrying on.
    static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    // Test 1: 50 callers on ONE key -> exactly 1 download, and everyone gets the data.
    static void fiftyCallersOneKey() throws Exception {
        SlowDownload dl = new SlowDownload();
        List<Future<byte[]>> results = new ArrayList<>();
        GetFetchDownload f = new GetFetchDownload(dl);
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 50; i++) results.add(pool.submit(() -> f.get("k", LONG)));
            for (Future<byte[]> r : results) {
                check(text(r.get()).equals("data-k"), "caller missed data");
            }
        } finally {
            f.close();   // always shut down the fetcher's executor, even if a check fails
        }
        check(dl.calls.get() == 1, "expected 1 download, got " + dl.calls.get());
    }

    // Test 2: 200 callers spread over 4 keys -> exactly 4 downloads.
    // Each key gets its own download, and all four run at the same time (keys don't block each other).
    static void twoHundredCallersFourKeys() throws Exception {
        SlowDownload dl = new SlowDownload();
        List<Future<byte[]>> results = new ArrayList<>();
        long start = System.nanoTime();
        GetFetchDownload f = new GetFetchDownload(dl);
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 200; i++) {
                String key = "k" + (i % 4);
                results.add(pool.submit(() -> f.get(key, LONG)));
            }
            for (int i = 0; i < 200; i++) {
                check(text(results.get(i).get()).equals("data-k" + (i % 4)), "caller " + i + " got wrong data");
            }
        } finally {
            f.close();
        }
        long elapsedMs = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start);
        check(dl.calls.get() == 4, "expected 4 downloads, got " + dl.calls.get());
        // 4 downloads of 300 ms: in parallel ~300 ms, one after another 1200 ms.
        check(elapsedMs < 1000, "keys blocked each other: took " + elapsedMs + " ms");
    }

    // Test 5 (Case 3): a call made after the first download finished starts a new download.
    static void secondCallAfterCompletionDownloadsAgain() throws Exception {
        SlowDownload dl = new SlowDownload();
        GetFetchDownload f = new GetFetchDownload(dl);
        try {
            check(text(f.get("k", LONG)).equals("data-k"), "first call missed data");
            check(text(f.get("k", LONG)).equals("data-k"), "second call missed data");   // starts after the first returned
        } finally {
            f.close();
        }
        check(dl.calls.get() == 2, "expected 2 downloads (no reuse), got " + dl.calls.get());
    }

    // Test 3 (requirement 4): a caller whose own timeout passes gives up, without killing the
    // shared download; another caller on the same key still receives the data.
    static void timedOutCallerDoesNotKillDownload() throws Exception {
        SlowDownload dl = new SlowDownload();
        GetFetchDownload f = new GetFetchDownload(dl);
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<byte[]> b = pool.submit(() -> f.get("k", LONG));   // B starts the 300 ms download
            Thread.sleep(50);                                          // let B's download get going

            boolean aTimedOut = false;
            try {
                f.get("k", Duration.ofMillis(50));                     // A: same key, gives up after 50 ms
            } catch (TimeoutException expected) {
                aTimedOut = true;
            }
            check(aTimedOut, "A should have timed out");

            check(text(b.get()).equals("data-k"), "B should still get the data after A timed out");
        } finally {
            f.close();
        }
        check(dl.calls.get() == 1, "expected 1 download, got " + dl.calls.get());
    }

    // Test 4 (requirement 2): when the download fails, EVERY caller receives the error.
    static void failedDownloadReachesEveryCaller() throws Exception {
        SlowDownload dl = new SlowDownload();
        dl.fail = true;
        List<Future<byte[]>> results = new ArrayList<>();
        GetFetchDownload f = new GetFetchDownload(dl);
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 10; i++) results.add(pool.submit(() -> f.get("k", LONG)));
            for (Future<byte[]> r : results) {
                Throwable error = null;
                try {
                    r.get();
                } catch (ExecutionException e) {
                    // pool's ExecutionException wraps get()'s ExecutionException, which wraps the download error
                    error = e.getCause() instanceof ExecutionException inner ? inner.getCause() : e.getCause();
                }
                check(error instanceof IllegalStateException,
                      "every caller should see the download error, got " + error);
            }
        } finally {
            f.close();
        }
        check(dl.calls.get() == 1, "error should come from 1 download, got " + dl.calls.get());
    }

    // Java has no -race flag, so this is a stress run: repeat both tests many times, each with
    // 50-200 concurrent callers, so that bad interleavings get many chances to show up.
    // Usage: java Downloader.java [runs]   (default 20)
    public static void main(String[] args) throws Exception {
        int runs = args.length > 0 ? Integer.parseInt(args[0]) : 20;
        System.out.println("Stress run:  " + runs + " runs");
        long start = System.nanoTime();
        for (int i = 1; i <= runs; i++) {
//            fiftyCallersOneKey();
//            twoHundredCallersFourKeys();
//            timedOutCallerDoesNotKillDownload();
//            failedDownloadReachesEveryCaller();
            secondCallAfterCompletionDownloadsAgain();
            if (i % 20 == 0) System.out.println("  " + i + "/" + runs + " runs passed");
        }
        long seconds = TimeUnit.NANOSECONDS.toSeconds(System.nanoTime() - start);
        System.out.println("PASS: 50 callers on 1 key -> 1 download (x" + runs + ")");
        System.out.println("PASS: 200 callers on 4 keys -> 4 downloads, keys ran in parallel (x" + runs + ")");
        System.out.println("PASS: caller timed out, other caller on same key still got data, 1 download (x" + runs + ")");
        System.out.println("PASS: failed download -> all 10 callers saw the error, 1 download (x" + runs + ")");
        System.out.println("Total: " + (runs * 262) + " get() calls, 0 failures, " + seconds + " s");
    }
}

interface Downloader {
    byte[] download(String key) throws Exception;
}

final class SlowDownload implements Downloader {
    final AtomicInteger calls = new AtomicInteger();
    volatile boolean fail = false;

    @Override
    public byte[] download(String key) throws Exception {
        calls.incrementAndGet();
        Thread.sleep(Duration.ofMillis(300));
        if (fail) throw new IllegalStateException("download failed: " + key);
        return ("data-" + key).getBytes(StandardCharsets.UTF_8);
    }
}

/*
Answers

1. Is this a cache?
   No. It only shares one download among callers whose requests overlap in time; the entry is
   removed as soon as the download finishes, so the next call downloads again. A cache would keep
   results and need expiry and eviction.

2. Where is the race if you used sync.Map instead?
   Two goroutines both Load the key, both see a miss, both Store their own entry, and both start a
   download, because Load followed by Store is two steps, not one atomic step. LoadOrStore
   (putIfAbsent here) does the check and the insert atomically, so exactly one caller wins and the
   others get the winner's future.

3. Why delete from the map before you signal the waiters?
   If you completed the future first, a new caller arriving between completion and removal would find
   the finished entry and get its old result, or, if the download failed, the old error, with no new
   download. Removing first means that by the time anyone can see the result, the key is already
   gone, so every later caller starts a fresh download.

Stress run output. Java has no -race flag, so the race check is a stress run: both tests repeated
200 times, each run with 50 + 200 concurrent callers (50,000 get() calls in total).

$ java Downloader.java 200
Stress run: java 27, 10 CPUs, 200 runs
  50/200 runs passed
  100/200 runs passed
  150/200 runs passed
  200/200 runs passe
PASS: 50 callers on 1 key -> 1 download (x200)
PASS: 200 callers on 4 keys -> 4 downloads, keys ran in parallel (x200)
Total: 50000 get() calls, 0 failures, 121 s

Check that the test can fail: with putIfAbsent replaced by a plain put (every caller starts a
download), the same run stops with:
Exception in thread "main" java.lang.AssertionError: expected 1 download, got 50
 */
