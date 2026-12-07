/*
Alternative to VolleyShot.java: no ExecutorCompletionService.
One CompletableFuture<Boolean> holds the answer; an AtomicInteger counts the shots still running.

STATE   answer: CompletableFuture<Boolean> (set once); remaining: AtomicInteger = number of shots.
LOCK    none: complete() is "first one wins" (later calls are ignored), decrementAndGet() is atomic.
WAITS   the caller only: answer.get().
WAKEUPS a shot that returns true      -> answer.complete(true)
        the LAST shot to finish        -> answer.complete(false)  (no-op if true already won)
EDGES   a shot that throws counts as false, and still decrements (finally), or the caller hangs;
        shutdownNow() in finally interrupts the rest without waiting (not close(): it waits for all);
        empty list -> false.

Why true can't lose to the "last one" false:
  in each task, complete(true) runs BEFORE that task's decrement. remaining hits 0 only after
  every task has decremented, so if any shot returned true, answer is already true by then.
*/
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public class VolleyShotFuture {

    // Nested so it doesn't clash with APIInterface in VolleyShot.java (same source folder).
    interface ShotApi {
        boolean shot(int index);
    }

    static boolean vollyShot(ShotApi api, List<Integer> indices) throws InterruptedException {
        if (indices.isEmpty()) return false;

        CompletableFuture<Boolean> answer = new CompletableFuture<>();
        AtomicInteger remaining = new AtomicInteger(indices.size());
        // IO-bound: one virtual thread per call, so every shot starts at once.
        ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor();

        try {
            for (int index : indices) {
                pool.execute(() -> {
                    try {
                        if (api.shot(index)) answer.complete(true);     // first true wins
                    } catch (RuntimeException e) {
                        // Policy: a failed shot counts as false.
                    } finally {
                        // ALWAYS count this shot as done, even if it threw.
                        if (remaining.decrementAndGet() == 0) answer.complete(false);
                    }
                });
            }
            return answer.get();          // wakes on the first true, or after the last false
        } catch (ExecutionException e) {
            // Unreachable: nothing calls completeExceptionally.
            throw new IllegalStateException(e.getCause());
        } finally {
            pool.shutdownNow();           // interrupt the losers, return right away
        }
    }

    // ---------------------------------------------------------------- tests

    static void check(boolean ok, String msg) {
        if (!ok) throw new AssertionError(msg);
    }

    static long msSince(long startNanos) {
        return (System.nanoTime() - startNanos) / 1_000_000;
    }

    static void sleepQuietly(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }

    // A bug that loses a decrement makes vollyShot hang; this turns the hang into a failure.
    static boolean runWithTimeout(ShotApi api, List<Integer> indices) throws Exception {
        ExecutorService ex = Executors.newSingleThreadExecutor();
        try {
            return ex.submit(() -> vollyShot(api, indices)).get(5, TimeUnit.SECONDS);
        } catch (TimeoutException e) {
            throw new AssertionError("vollyShot hung for 5 s");
        } finally {
            ex.shutdownNow();
        }
    }

    // Index 2 hits after 100 ms; the others take 5 s. Must return true well under 1 s,
    // and the other 4 shots must be interrupted.
    static void returnsOnFirstTrue() throws Exception {
        AtomicInteger interrupted = new AtomicInteger();
        ShotApi api = i -> {
            try { Thread.sleep(i == 2 ? 100 : 5000); }
            catch (InterruptedException e) { interrupted.incrementAndGet(); return false; }
            return i == 2;
        };
        long t = System.nanoTime();
        boolean r = runWithTimeout(api, List.of(1, 2, 3, 4, 5));
        long ms = msSince(t);
        check(r, "expected true");
        check(ms < 1000, "waited for the batch: " + ms + " ms");
        sleepQuietly(200);
        check(interrupted.get() == 4, "expected 4 interrupted shots, got " + interrupted.get());
    }

    // The true shot is the SLOWEST: the answer must still be true, not the "last one" false.
    static void slowestTrueStillWins() throws Exception {
        ShotApi api = i -> { sleepQuietly(i == 5 ? 300 : 50); return i == 5; };
        check(runWithTimeout(api, List.of(1, 2, 3, 4, 5)), "slowest true should win");
    }

    // All false: false, and only after the slowest call (~500 ms).
    static void allFalseWaitsForAll() throws Exception {
        ShotApi api = i -> { sleepQuietly(100L * i); return false; };
        long t = System.nanoTime();
        check(!runWithTimeout(api, List.of(1, 2, 3, 4, 5)), "expected false");
        long ms = msSince(t);
        check(ms >= 500, "returned false before every call finished: " + ms + " ms");
    }

    static void emptyIsFalse() throws Exception {
        check(!runWithTimeout(i -> true, List.of()), "empty list should be false");
    }

    // A throwing shot counts as false; true still wins. All throwing -> false, without hanging.
    static void failedShotCountsAsFalse() throws Exception {
        ShotApi api = i -> {
            if (i == 1) throw new RuntimeException("boom");
            sleepQuietly(100);
            return i == 2;
        };
        check(runWithTimeout(api, List.of(1, 2)), "true should win over a failure");
        ShotApi allFail = i -> { throw new RuntimeException("boom"); };
        check(!runWithTimeout(allFail, List.of(1, 2, 3)), "all failures should be false");
    }

    // 1000 calls of 200 ms, only the last index hits: all at once -> ~200 ms, not waves.
    static void thousandCallsRunAtOnce() throws Exception {
        List<Integer> idx = new ArrayList<>();
        for (int i = 0; i < 1000; i++) idx.add(i);
        ShotApi api = i -> { sleepQuietly(200); return i == 999; };
        long t = System.nanoTime();
        check(runWithTimeout(api, idx), "expected true");
        long ms = msSince(t);
        check(ms < 700, "calls ran in waves: " + ms + " ms");
    }

    public static void main(String[] args) throws Exception {
        int runs = args.length > 0 ? Integer.parseInt(args[0]) : 5;
        long t = System.nanoTime();
        for (int run = 0; run < runs; run++) {
            returnsOnFirstTrue();      System.out.println("PASS returnsOnFirstTrue");
            slowestTrueStillWins();    System.out.println("PASS slowestTrueStillWins");
            allFalseWaitsForAll();     System.out.println("PASS allFalseWaitsForAll");
            emptyIsFalse();            System.out.println("PASS emptyIsFalse");
            failedShotCountsAsFalse(); System.out.println("PASS failedShotCountsAsFalse");
            thousandCallsRunAtOnce();  System.out.println("PASS thousandCallsRunAtOnce");
        }
        System.out.println("Total: " + runs + " runs, 0 failures, " + msSince(t) / 1000 + " s");
    }
}
