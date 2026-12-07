/*
https://www.1point3acres.com/interview/thread/1172917
Problem: Call a slow API concurrently and return true if any call returns true
You are given a blocking API that may take 1–10 seconds to respond:


OR

Combining Results From a Slow Blocking API Concurrently
Given a blocking `shot(index) -> bool` that takes 1-10 seconds, implement `volleyShot(indices) -> bool` that runs the calls concurrently and returns True as soon as any call returns True. Waiting for the whole ThreadPoolExecutor batch to finish before answering is treated as incorrect.


# API that may take 1-10 seconds to respond
def shot(index) -> bool:
    ...
Implement:

# Given a list of indices, return True if any call to shot returns True.
# Return False only if all calls return False.
def volleyShot(indices) -> bool:
    ...
Requirements
Use concurrency to speed up total runtime.
Return as soon as any shot(i) returns True (do not wait for all tasks).
Return False only if all calls return False.
Discuss how you would handle:
Cancelling/stopping outstanding tasks if supported.
Choosing thread-pool / coroutine-pool size.
Constraints (state assumptions if needed)
len(indices) can be up to 1e3.
shot is an IO-bound blocking call (1–10 seconds per call).
Examples
indices = [1,2,3]: if shot(2)=True and returns first, volleyShot([1,2,3]) should return True quickly.
indices = [1,2]: if both return False, return False.




Given a blocking `shot(index) -> bool` that takes 1-10 seconds,
 implement `volleyShot(indices) -> bool` that runs the calls concurrently and returns True as soon as any call returns True.
 Waiting for the whole ThreadPoolExecutor batch to finish before answering is treated as incorrect.

 */
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

// API that may take 1-10 seconds to respond
interface APIInterface {
     boolean shot(int index);
}

/*
// Given a list of indices, return True if any of the shot calls returns True
Boolean volleyShot(List<Integer> indices);

The calls should run concurrently — this is a concurrent-programming round.
The function must return True as soon as any call returns True, without waiting for the remaining calls.
Return False only once every call has returned False.

 */

final class SlowVolleyShot {

    // Given a list of indices, return True if any of the shot calls returns True.
    // Throws InterruptedException: if the caller is cancelled we have no answer,
    // and returning false would wrongly mean "no shot hit".
    public boolean volleyShot(APIInterface api, List<Integer> indices) throws InterruptedException {
        if (indices.isEmpty()) return false;

        // IO-bound work: one virtual thread per call, so all 1e3 calls run at once
        // (worst case ~10 s). A fixed pool capped at 200 would run in waves (~50 s).
        // Cap it only if the API has a rate limit.
        ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor();
        // ExecutorCompletionService gives you results in the order they finish.
        CompletionService<Boolean> cs = new ExecutorCompletionService<>(pool);

        try {
            for (int index : indices) {
                cs.submit(() -> api.shot(index));
            }

            // Consume results in completion order; return on the first true.
            for (int i = 0; i < indices.size(); i++) {
                try {
                    // cs.take() returns the first shot to finish, whichever one it is.
                    if (Boolean.TRUE.equals(cs.take().get())) return true;
                } catch (ExecutionException e) {
                    // Policy: a failed shot counts as false; keep waiting on the rest.
                }
            }
            return false;
        } finally {
            // Interrupts the threads and returns right away.
            // Not try-with-resources: close() would block until every in-flight shot finishes.
            // Only cooperative shots stop; one that ignores interrupts runs on in the background.
            pool.shutdownNow();
        }
    }
}


class API implements APIInterface {

    @Override
    public boolean shot(int index) {
        try {
            // Simulate a slow blocking call: 1-10 seconds (upper bound is exclusive, hence 10_001)
            Thread.sleep(ThreadLocalRandom.current().nextInt(1000, 10_001));
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
        boolean hit = index == 4; // deterministic: only index 4 hits
        System.out.println("shot(" + index + ") = " + hit);
        return hit;
    }
}

public class VolleyShot {

    static void check(boolean ok, String msg) {
        if (!ok) throw new AssertionError(msg);
    }

    static long msSince(long startNanos) {
        return (System.nanoTime() - startNanos) / 1_000_000;
    }

    static void sleepQuietly(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }

    // Index 2 hits after 100 ms; the others take 5 s. An early return must take well under 1 s,
    // and the other 4 shots must be interrupted.
    static void returnsOnFirstTrue() throws Exception {
        AtomicInteger interrupted = new AtomicInteger();
        APIInterface api = i -> {
            try { Thread.sleep(i == 2 ? 100 : 5000); }
            catch (InterruptedException e) { interrupted.incrementAndGet(); return false; }
            return i == 2;
        };
        long t = System.nanoTime();
        boolean r = new SlowVolleyShot().volleyShot(api, List.of(1, 2, 3, 4, 5));
        long ms = msSince(t);
        check(r, "expected true");
        check(ms < 1000, "waited for the batch: " + ms + " ms");
        sleepQuietly(200); // let the interrupted shots record it
        check(interrupted.get() == 4, "expected 4 interrupted shots, got " + interrupted.get());
    }

    // All false: return false only after the slowest call (~500 ms).
    static void allFalseWaitsForAll() throws Exception {
        APIInterface api = i -> { sleepQuietly(100L * i); return false; };
        long t = System.nanoTime();
        check(!new SlowVolleyShot().volleyShot(api, List.of(1, 2, 3, 4, 5)), "expected false");
        long ms = msSince(t);
        check(ms >= 500, "returned false before every call finished: " + ms + " ms");
    }

    static void emptyIsFalse() throws Exception {
        check(!new SlowVolleyShot().volleyShot(i -> true, List.of()), "empty list should be false");
    }

    // A throwing shot counts as false; a later true still wins. All throwing -> false.
    static void failedShotCountsAsFalse() throws Exception {
        APIInterface api = i -> {
            if (i == 1) throw new RuntimeException("boom");
            sleepQuietly(100);
            return i == 2;
        };
        check(new SlowVolleyShot().volleyShot(api, List.of(1, 2)), "true should win over a failure");
        APIInterface allFail = i -> { throw new RuntimeException("boom"); };
        check(!new SlowVolleyShot().volleyShot(allFail, List.of(1, 2, 3)), "all failures should be false");
    }

    // 1000 calls of 200 ms each, only the last index hits. All run at once -> ~200 ms.
    // A pool capped at 200 would run 5 waves -> ~1000 ms.
    static void thousandCallsRunAtOnce() throws Exception {
        List<Integer> idx = new ArrayList<>();
        for (int i = 0; i < 1000; i++) idx.add(i);
        APIInterface api = i -> { sleepQuietly(200); return i == 999; };
        long t = System.nanoTime();
        check(new SlowVolleyShot().volleyShot(api, idx), "expected true");
        long ms = msSince(t);
        check(ms < 700, "calls ran in waves: " + ms + " ms");
    }

    public static void main(String[] args) throws Exception {
        int runs = args.length > 0 ? Integer.parseInt(args[0]) : 5;
        long t = System.nanoTime();
        for (int run = 0; run < runs; run++) {
            returnsOnFirstTrue();      System.out.println("PASS returnsOnFirstTrue");
            allFalseWaitsForAll();     System.out.println("PASS allFalseWaitsForAll");
            emptyIsFalse();            System.out.println("PASS emptyIsFalse");
            failedShotCountsAsFalse(); System.out.println("PASS failedShotCountsAsFalse");
            thousandCallsRunAtOnce();  System.out.println("PASS thousandCallsRunAtOnce");
        }
        System.out.println("Total: " + runs + " runs, 0 failures, " + msSince(t) / 1000 + " s");

        // Demo with the random 1-10 s API (only index 4 hits).
        SlowVolleyShot s = new SlowVolleyShot();
        APIInterface api = new API();
        long start = System.nanoTime();
        boolean r = s.volleyShot(api, List.of(1, 2, 3, 4, 5, 6));
        System.out.println("Result: " + r + " in " + msSince(start) + " ms");
    }
}
