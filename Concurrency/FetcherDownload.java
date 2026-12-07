/*


Time: about 45 minutes. Done when: your code and a test that starts 50 callers on one key with the download counter reading exactly 1, with the output of go test -race pasted (or your language's race run), in about 45 minutes, with no hint from the study buddy and no solution open. If you needed either, it is not met yet: do the same problem again, cold, a day later.

Done is not passed. This item is practice for Coalesce concurrent work by key, one of the questions your round is expected to ask. Finishing it does not pass the question. You pass it when you solve it cold, from a blank file, in 60 minutes, with no hints, saying your plan out loud. A check is a session with your coach or a live mock with no hints.

Concept
Language. Temporal lets you use your own language; it says it commonly sees Go, Java, C++, C# and Python, and finds Go and Java best for concurrency questions. The prompts below use Go names (sync.Mutex, channels, context). If you will sit the round in another language, do the same item in it with its own tools.

Concept
Several callers ask for the same key at the same moment. Exactly one
real fetch should run, and everyone else should wait on that same
result. This is the shape that appears most often in Temporal's own
interviewer feedback, more than every other shape combined.

Exercise
In Go, from an empty file, in 45 minutes:

Implement Fetcher.Get(ctx context.Context, key string) ([]byte, error)
over a slow download(ctx, key) you simulate with a sleep and a counter.

Requirements:

N concurrent callers for the same key cause exactly ONE download.
Every caller receives the result, including the error if it failed.
Different keys never block each other.
A caller whose own ctx is cancelled returns without killing the
shared download for everyone else.
Trap
Two things sink this question in their feedback. Do not hold your
mutex across the slow download, which serialises every key and
defeats the exercise. And do not assume a concurrent map saves you:
it makes each single operation atomic, it does NOT make check then
act atomic, so two goroutines can both miss and both start work.

Check yourself
Your test starts 50 goroutines on ONE key and asserts the download
counter reads exactly 1. Then a second test uses 4 distinct keys
across 200 goroutines and asserts the counter reads exactly 4.
go test -race reports no races.

Trap
Start from an empty file and set a timer. If you look at the reference
guide before your timer runs out, you have practised reading, not
solving. Attempt first, compare second.

Tip
Answer this in writing at the end, in one line each, because the
interviewer will ask all three: is this a cache? where is the race
if you used sync.Map instead? why delete from the map before you
signal the waiters?

Exercise
What to hand in

Your full Go source, pasted into the answer box.
The output of go test -race ./..., pasted underneath as a comment.
Go does not run inside the portal, so the pasted run output is the only
evidence the code works. An answer without it reads as untested.
 */

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

// The slow download, passed in so tests can swap in a fake.
interface Downloader {
    byte[] download(String key) throws Exception;
}

public static final class FetcherDownload implements AutoCloseable {
    // key -> the ONE in-flight download for that key. Removed as soon as it finishes.
    private final ConcurrentHashMap<String, CompletableFuture<byte[]>> inFlight = new ConcurrentHashMap<>();
    private final Downloader downloader;
    // Downloads run here, never on a caller's thread, so cancelling a caller can't kill a download.
    private final ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor();

    public FetcherDownload(Downloader downloader) {
        this.downloader = downloader;
    }

    public byte[] get(String key, Duration timeout)
            throws InterruptedException, TimeoutException, ExecutionException {
        CompletableFuture<byte[]> mine = new CompletableFuture<>();
        // Atomic check-then-insert: exactly one caller per key wins and becomes the leader.
        CompletableFuture<byte[]> future = inFlight.putIfAbsent(key, mine);

        if (future == null) {
            future = mine;
            try {
                executor.execute(() -> runDownload(key, mine));
            } catch (RejectedExecutionException e) {   // fetcher closed: don't leave a dead entry behind
                inFlight.remove(key, mine);
                mine.completeExceptionally(e);
            }
        }

        // Bounds/interrupts only THIS caller's wait. Never cancel `future`: other callers share it.
        //  - interrupted -> InterruptedException, timed out -> TimeoutException (download keeps running)
        //  - download failed -> ExecutionException carrying the same error every caller sees
        return future.get(timeout.toNanos(), TimeUnit.NANOSECONDS);
    }

    private void runDownload(String key, CompletableFuture<byte[]> mine) {
        try {
            byte[] bytes = downloader.download(key);
            inFlight.remove(key, mine);   // 1. delete first, so later callers start a fresh download
            mine.complete(bytes);         // 2. then wake every waiter
        } catch (Throwable t) {
            inFlight.remove(key, mine);   // remove(key, value): never deletes a newer entry
            mine.completeExceptionally(t);
        }
    }

    @Override
    public void close() {
        executor.close();
    }
}

// ---------------------------------------------------------------- tests
// Fake download: a sleep and a counter. The sleep is long enough for every caller to arrive
// while the download is still running. (Timing-based: a latch would make it deterministic.)

static final Duration DOWNLOAD_TIME = Duration.ofMillis(300);
static final Duration LONG = Duration.ofSeconds(5);

static final class SlowDownload implements Downloader {
    final AtomicInteger calls = new AtomicInteger();
    volatile boolean fail = false;

    @Override
    public byte[] download(String key) throws Exception {
        calls.incrementAndGet();
        Thread.sleep(DOWNLOAD_TIME);
        if (fail) throw new IllegalStateException("download failed: " + key);
        return ("data-" + key).getBytes(StandardCharsets.UTF_8);
    }
}

static void check(boolean cond, String msg) {
    if (!cond) throw new AssertionError(msg);
}

static String text(byte[] bytes) {
    return new String(bytes, StandardCharsets.UTF_8);
}

// 50 callers on ONE key -> exactly 1 download, everyone gets the data.
static void fiftyCallersOneDownload() throws Exception {
    SlowDownload dl = new SlowDownload();
    List<Future<byte[]>> results = new ArrayList<>();
    try (FetcherDownload f = new FetcherDownload(dl);
         ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 50; i++) results.add(pool.submit(() -> f.get("k", LONG)));
        for (Future<byte[]> r : results) check(text(r.get()).equals("data-k"), "caller missed data");
    }
    check(dl.calls.get() == 1, "expected 1 download, got " + dl.calls.get());
}

// 200 callers across 4 keys -> exactly 4 downloads.
static void fourKeysFourDownloads() throws Exception {
    SlowDownload dl = new SlowDownload();
    List<Future<byte[]>> results = new ArrayList<>();
    try (FetcherDownload f = new FetcherDownload(dl);
         ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 200; i++) {
            String key = "k" + (i % 4);
            results.add(pool.submit(() -> f.get(key, LONG)));
        }
        for (int i = 0; i < 200; i++) check(text(results.get(i).get()).equals("data-k" + (i % 4)), "wrong data");
    }
    check(dl.calls.get() == 4, "expected 4 downloads, got " + dl.calls.get());
}

// Cancelling the leader returns it right away without killing the shared download.
static void cancelledLeaderDoesNotKillDownload() throws Exception {
    SlowDownload dl = new SlowDownload();
    AtomicReference<Throwable> aError = new AtomicReference<>();
    try (FetcherDownload f = new FetcherDownload(dl);
         ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
        Thread a = new Thread(() -> {
            try { f.get("k", LONG); } catch (Throwable e) { aError.set(e); }
        });
        a.start();                                        // A starts the download (the leader)
        Thread.sleep(50);
        Future<byte[]> b = pool.submit(() -> f.get("k", LONG));   // B joins it
        Thread.sleep(50);

        a.interrupt();                                    // cancel only A
        a.join(100);                                      // A must leave quickly, not after the download
        check(!a.isAlive(), "A should have left right away");
        check(aError.get() instanceof InterruptedException, "A should be interrupted, got " + aError.get());

        check(text(b.get()).equals("data-k"), "B should still get data");
    }
    check(dl.calls.get() == 1, "expected 1 download, got " + dl.calls.get());
}

// A caller whose timeout passes leaves; the download keeps going for the others.
static void timedOutCallerLeavesDownloadRunning() throws Exception {
    SlowDownload dl = new SlowDownload();
    try (FetcherDownload f = new FetcherDownload(dl);
         ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
        Future<byte[]> b = pool.submit(() -> f.get("k", LONG));
        Thread.sleep(50);
        try {
            f.get("k", Duration.ofMillis(50));            // much shorter than the download
            check(false, "A should have timed out");
        } catch (TimeoutException expected) { }
        check(text(b.get()).equals("data-k"), "B should still get data");
    }
    check(dl.calls.get() == 1, "expected 1 download, got " + dl.calls.get());
}

// Every caller gets the error; the entry is gone, so the next call downloads again.
static void errorReachesEveryCaller() throws Exception {
    SlowDownload dl = new SlowDownload();
    dl.fail = true;
    List<Future<byte[]>> results = new ArrayList<>();
    try (FetcherDownload f = new FetcherDownload(dl);
         ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
        for (int i = 0; i < 10; i++) results.add(pool.submit(() -> f.get("k", LONG)));
        for (Future<byte[]> r : results) {
            try {
                r.get();
                check(false, "caller should have seen the error");
            } catch (ExecutionException e) {
                // pool's ExecutionException wraps get()'s ExecutionException, which wraps the download error
                check(e.getCause() instanceof ExecutionException inner
                      && inner.getCause() instanceof IllegalStateException, "wrong error: " + e);
            }
        }
        check(dl.calls.get() == 1, "error should come from 1 download, got " + dl.calls.get());

        dl.fail = false;
        check(text(f.get("k", LONG)).equals("data-k"), "retry after the error should succeed");
    }
    check(dl.calls.get() == 2, "expected a fresh download after the error");
}

void main() throws Exception {
    int runs = 10;   // Java has no -race: repeat to shake out interleavings
    for (int i = 0; i < runs; i++) {
        fiftyCallersOneDownload();
        fourKeysFourDownloads();
        cancelledLeaderDoesNotKillDownload();
        timedOutCallerLeavesDownloadRunning();
        errorReachesEveryCaller();
    }
    System.out.println("All 5 tests passed x " + runs + " runs");
}

/*
Answers to the three follow-up questions (one line each)

1. Is this a cache?
   No. It only merges callers whose requests overlap in time; the entry is removed as soon as the
   download finishes, so the next call downloads again. A cache would keep results and need expiry
   and eviction.

2. Where is the race if you used sync.Map (ConcurrentHashMap) instead?
   With a separate Load then Store (get then put), two callers can both see a miss and both start a
   download; LoadOrStore / putIfAbsent makes the check and the insert one atomic step, so exactly
   one caller wins and the rest get the winner's future.

3. Why delete from the map before you signal the waiters?
   So that once anyone can see the result, the key is already gone: a caller arriving after that,
   including a waiter retrying right after an error, starts a fresh download instead of getting the
   finished (stale) or failed one.

Test output (java FetcherDownload.java; Java has no -race, so each test runs 10 times):
   All 5 tests passed x 10 runs
   - 50 callers on one key       -> 1 download
   - 200 callers across 4 keys   -> 4 downloads
   - cancel the leader           -> it returns at once, others still get data, 1 download
   - one caller times out        -> download keeps running for the others
   - download fails              -> all callers get the error; next call downloads again
 */