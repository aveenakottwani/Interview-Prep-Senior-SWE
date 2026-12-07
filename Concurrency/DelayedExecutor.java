
/*
Time: about 45 minutes. Done when: your code, tests for the delay order and both shutdown modes,
and the race run output pasted, in about 45 minutes, with no hint from the study buddy and no solution open.
If you needed either, it is not met yet: do the same problem again, cold, a day later.

Done is not passed. This item is practice for A task executor with delayed tasks and a draining shutdown,
one of the questions your round is expected to ask. Finishing it does not pass the question.

You pass it when you solve it cold, from a blank file, in 60 minutes, with no hints, saying your plan out loud.
A check is a session with your coach or a live mock with no hints.

Concept
Language. Temporal lets you use your own language; it says it commonly sees Go, Java, C++, C# and Python,
and finds Go and Java best for concurrency questions. The prompts below use Go names (sync.Mutex, channels, context).
 If you will sit the round in another language, do the same item in it with its own tools.

Concept
A fixed pool of workers pulls tasks off a queue. The interesting part  is not the pool, it is what happens at the edges:
a task that should run later, and a shutdown that must not lose work.

Temporal's feedback  shows the delay extension is where candidates come apart.

Exercise
In Go, from an empty file, in 45 minutes:

Build an executor with three methods:

1. Submit(fn func()) runs the task as soon as a worker is free.
2. SubmitAfter(fn func(), d time.Duration) runs it no earlier than d.
3. Shutdown(drain bool) stops accepting new work.
    -   With drain true it returns once queued tasks have run;
    - with drain false it returns once  in-flight tasks finish and the queue is dropped.

Trap
Busy-waiting is the single most punished thing in Temporal's whole
feedback set. A real rejected candidate tried three things in a row,  all wrong: a thread per task calling Sleep, then re-queueing unready
tasks to the back of the queue, then capping a worker's wait at 30  seconds. No for {} polling. No sleeping to wait for a condition.

Check yourself
Submit three tasks in the order third, first, second, with delays that should reverse them. Assert they fire as first, second, third. Then
assert that a task submitted with a SHORTER delay while a worker is  already waiting still fires on time, which proves you are not simply  sleeping out the first deadline. Then assert Shutdown(true) runs  everything queued and Shutdown(false) does not. go test -race clean.


Trap
Start from an empty file and set a timer. If you look at the reference  guide before your timer runs out, you have practised reading, not  solving. Attempt first, compare second.

Tip
Go's sync.Cond has no timed Wait, which is a real gap and worth  naming out loud in the interview. Either drive it with a time.Timer  that broadcasts, or skip sync.Cond and use a channel plus a timer in  a select. Both are good answers as long as you can say why you chose.

Exercise
What to hand in

Your full Go source, pasted into the answer box.
The output of go test -race ./..., pasted underneath as a comment.
Go does not run inside the portal, so the pasted run output is the only  evidence the code works. An answer without it reads as untested.
 */
/*
1. Problem statement: All state sits behind one lock. A worker either waits forever (empty heap), waits until the head's deadline, or exits on shutdown, and every change that could end a wait signals the condition.

 - STATE: heap of (deadline, seq, task); shutdown flag; drain flag; list of worker threads
    For every task submitted , we want to add the time absolute time(not delay) Systen.nanoseconds+d and on tie use sequence number to decide which will run first.Use shutdown flag to decide if we can submit new tasks or not
 - LOCK: one ReentrantLock guards all state; Condition changed
    when the heap has new tasks to be executed  so use lock to get items from the heap.one ReentrantLock guards heap + flags; Condition changed; worker peeks, waits and polls under that same lock.
 - WAITS: worker waits (a) forever if the heap is empty, (b) Heap is not empty: awaitNanos(head.deadline - now) if the
   head isn't due, (c) not at all if shutting down and there's nothing left to run
 - WAKEUPS: submit* signals when the new task becomes the head; shutdown calls signalAll
 - EDGES: reject after shutdown; catch task exceptions; run tasks outside the lock to stop blocking slow runs; join workers



 */

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.PriorityQueue;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;


public class DelayedExecutor {


    record Task(long deadline, Runnable runnable, long sequence) implements Comparable<Task> {
        @Override
        public int compareTo(Task other) {
            int cmp = Long.compare(this.deadline, other.deadline);
            return cmp != 0 ? cmp : Long.compare(this.sequence, other.sequence);
        }
    }
    private final PriorityQueue<Task> heap;
    private long sequence;
    private boolean shutdownFlag;
    private boolean drainMode;
    private final List<Thread> workers = new ArrayList<>();   // kept so shutdown() can join() them
    private final ReentrantLock lock = new ReentrantLock();
    private  final Condition changed = lock.newCondition();

    public DelayedExecutor(int nWorkers){
        this.heap=new PriorityQueue<Task>();
        this.sequence=0L;
        this.shutdownFlag=false;
        this.drainMode=false;
        for (int i = 0; i < nWorkers; i++) {
            Thread t = new Thread(this::workerLoop, "delayed-worker-" + i);
            workers.add(t);
            t.start();
        }

    }

    private void workerLoop() {
        while (true) {                       // outer loop: one worker runs MANY tasks, not one
            Task runTask;
            lock.lock();
            try {
                while (true) {               // inner loop: re-check everything after every wake-up
                    if (shutdownFlag && (heap.isEmpty() || !drainMode)) {
                        // nothing left to run, or drain is false and the queue is dropped
                        return;              // the finally below still unlocks
                    }
                    // not shut down, or shut down with drain=true and tasks still queued
                    Task head = heap.peek();
                    if (head == null) {
                        changed.await();                     // case (a): heap empty -> wait until a submit/shutdown signals
                    } else {
                        long wait = head.deadline - System.nanoTime();
                        if (wait <= 0) {                     // head is due: take it
                            runTask = heap.poll();
                            if (!heap.isEmpty()) {
                                changed.signal();            // hand off: let another worker watch the next head
                            }
                            break;
                        }
                        changed.awaitNanos(wait);            // case (b): wait until the head is due OR a new head/shutdown signals
                    }
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                return;                                      // interrupted worker exits
            } finally {
                lock.unlock();                               // released on every path: break, return, exception
            }

            try {
                runTask.runnable().run();                    // outside the lock: slow tasks don't block other workers
            } catch (Throwable t) {
                // a failing task must not kill the worker; log and keep going
                System.err.println("task failed: " + t);
            }
        }
    }

    void submit(Runnable task) //runs the task as soon as a worker is free.
    {
        submitAfter(task, Duration.ZERO);
    }

    void submitAfter(Runnable task, Duration d)// runs it no earlier than d.
    {
        lock.lock();
        try{
            if(shutdownFlag){
                throw new RejectedExecutionException("shutdown started....");
            }
            long deadline=System.nanoTime() + d.toNanos();

            this.sequence++;
            Task currentTask=new Task(deadline,task,sequence);
            heap.add(currentTask);

            Task headTask=heap.peek();

            if(headTask!= null && headTask.equals(currentTask)){
                changed.signal();// signal one worker thread to start processing this task
            }


        } finally {
            lock.unlock();
        }


    }

    // stops accepting new work.
    //    -   With drain true it returns once queued tasks have run;
    //    - with drain false it returns once  in-flight tasks finish and the queue is dropped.
    void shutdown(boolean drain) throws InterruptedException {
        lock.lock();
        try{
            shutdownFlag=true;
            drainMode=drain;
            if(!drainMode){//  - with drain false it returns once  in-flight tasks finish and the queue is dropped.
                this.heap.clear();
            }
            changed.signalAll();   // EVERY worker must wake and see the flag, or join() below hangs
        } finally {
            lock.unlock();         // always released, even if something above throws
        }
        // Outside lock  this join()
        //what happens if you join while still holding the lock:
        //
        //1. shutdown holds the lock and calls worker.join(). It waits for the worker to end.
        //2. The worker wakes up from await(). To return from await(), a thread must get the lock back first.
        //3. The lock is held by shutdown, which won't release it until the worker ends.
        //4. Each one waits for the other forever: a deadlock.
        for (Thread t : workers) {
            t.join();              // wait until this worker has returned from workerLoop()
        }

    }
}


static void check(boolean ok, String msg) {
    if (!ok) throw new AssertionError(msg);
}
void testReverseOrder(int nWorkers) throws InterruptedException {
    DelayedExecutor exec = new DelayedExecutor(nWorkers);
    ConcurrentLinkedQueue<String> queue=new ConcurrentLinkedQueue<>();
    exec.submitAfter(()-> {queue.add("C");}, Duration.ofMillis(300));
    exec.submitAfter(()-> {queue.add("A");}, Duration.ofMillis(100));
    exec.submitAfter(()-> {queue.add("B");}, Duration.ofMillis(200));
    exec.shutdown(true);   // returns only after every queued task has run and every worker has exited
    System.out.println("testReverseOrder: order: "+List.copyOf(queue));
    check(List.copyOf(queue).equals(List.of("A", "B", "C")),
            "wrong order: " + queue);
}

public record Pair(String task, double timestart){};

void testShorterDelayWhileWaiting(int nWorkers) throws InterruptedException {
    DelayedExecutor exec = new DelayedExecutor(nWorkers);
    ConcurrentLinkedQueue<Pair> queue = new ConcurrentLinkedQueue<>();
    long start=System.nanoTime();
    exec.submitAfter(()-> {queue.add(new Pair("A",(System.nanoTime()-start)/ 1_000_000_000.0));}, Duration.ofMillis(1000));
    Thread.sleep(50);
    exec.submitAfter(()-> {queue.add(new Pair("B",(System.nanoTime()-start)/ 1_000_000_000.0));}, Duration.ofMillis(100));
    exec.shutdown(true);
    System.out.println("testShorterDelayWhileWaiting: order: "+List.copyOf(queue));
    List<String> queueList=queue.stream().map(kv-> kv.task).toList();
    check(List.copyOf(queueList).equals(List.of("B", "A")),
            "wrong order: " + queue);
    // The order alone doesn't prove much: a worker that sleeps out A's 1 s deadline would still run
    // B first afterwards. What proves it is WHEN B fired: ~0.15 s, not after A's 1 s.
    double bAt = queue.stream().filter(kv -> kv.task.equals("B")).findFirst().orElseThrow().timestart;
    check(bAt < 0.4, "B fired at " + bAt + " s: the worker slept out A's deadline");


}

// Test 3: shutdown(true) runs everything that was queued, including tasks whose delay has not passed yet.
// 1 worker is kept busy by a slow task, so the 5 counting tasks are still in the queue when shutdown starts.
void testDrainTrueRunsEverything() throws InterruptedException {
    DelayedExecutor exec = new DelayedExecutor(1);
    AtomicInteger count = new AtomicInteger();
    AtomicBoolean slowFinished = new AtomicBoolean();

    exec.submit(() -> { sleepQuietly(200); slowFinished.set(true); });  // occupies the only worker
    Thread.sleep(50);                                                    // let the worker take it
    for (int i = 0; i < 5; i++)                                          // 5 DELAYED tasks, due 100-300 ms
        exec.submitAfter(count::incrementAndGet, Duration.ofMillis(100 + 50 * i));

    exec.shutdown(true);                                                 // drain: waits for all 5 deadlines and runs them
    System.out.println("testDrainTrueRunsEverything: ran " + count.get() + " of 5 queued");
    check(slowFinished.get(), "the in-flight task should have finished");
    check(count.get() == 5, "drain should run all 5 queued tasks, ran " + count.get());
}

// Test 4: shutdown(false) lets the in-flight task finish but drops everything queued.
void testDrainFalseDropsQueue() throws InterruptedException {
    DelayedExecutor exec = new DelayedExecutor(1);
    AtomicInteger count = new AtomicInteger();
    AtomicBoolean slowFinished = new AtomicBoolean();

    exec.submit(() -> { sleepQuietly(200); slowFinished.set(true); });
    Thread.sleep(50);                       // without this, shutdown could clear the slow task too
    for (int i = 0; i < 5; i++)                                          // 5 DELAYED tasks, due 100-300 ms
        exec.submitAfter(count::incrementAndGet, Duration.ofMillis(100 + 50 * i));

    exec.shutdown(false);                   // drop: none of the 5 may run
    System.out.println("testDrainFalseDropsQueue: ran " + count.get() + " of 5 queued");
    check(slowFinished.get(), "shutdown(false) must still wait for the in-flight task");
    check(count.get() == 0, "drop should run 0 queued tasks, ran " + count.get());

    boolean rejected = false;               // and nothing new is accepted after shutdown
    try { exec.submit(() -> {}); } catch (RejectedExecutionException e) { rejected = true; }
    check(rejected, "submit after shutdown should throw RejectedExecutionException");
}

static void sleepQuietly(long ms) {
    try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
}

// Test 5: Java has no -race flag, so this is a stress run: repeat every test many times so bad
// interleavings get many chances to show up. Usage: java DelayedExecutor.java [runs]  (default 20)
void main(String[] args) throws InterruptedException {
    int runs = args.length > 0 ? Integer.parseInt(args[0]) : 20;
    long start = System.nanoTime();
    for (int i = 1; i <= runs; i++) {
        testReverseOrder(2);
        testShorterDelayWhileWaiting(1);
        testDrainTrueRunsEverything();
        testDrainFalseDropsQueue();
    }
    long seconds = TimeUnit.NANOSECONDS.toSeconds(System.nanoTime() - start);
    System.out.println();
    System.out.println("PASS: delayed tasks fire in deadline order (x" + runs + ")");
    System.out.println("PASS: shorter delay submitted while a worker waits fires on time (x" + runs + ")");
    System.out.println("PASS: shutdown(true) runs every queued task (x" + runs + ")");
    System.out.println("PASS: shutdown(false) finishes in-flight, drops queue, rejects new work (x" + runs + ")");
    System.out.println("Total: " + runs + " runs, 0 failures, " + seconds + " s");
}

/*
Race check. Java has no -race flag (and no thread sanitizer for JVM code), so the race check is a
stress run: all four tests repeated 20 times, with 1-2 worker threads racing submitters and shutdown.

$ java DelayedExecutor.java 20
testReverseOrder: order: [A, B, C]
testShorterDelayWhileWaiting: order: [Pair[task=B, timestart=0.16452725], Pair[task=A, timestart=1.005996709]]
testDrainTrueRunsEverything: ran 5 of 5 queued
testDrainFalseDropsQueue: ran 0 of 5 queued
... (same 4 lines for each of the 20 runs)

PASS: delayed tasks fire in deadline order (x20)
PASS: shorter delay submitted while a worker waits fires on time (x20)
PASS: shutdown(true) runs every queued task (x20)
PASS: shutdown(false) finishes in-flight, drops queue, rejects new work (x20)
Total: 20 runs, 0 failures, 37 s

Check that the test can fail: with changed.awaitNanos(wait) replaced by Thread.sleep(wait) (the
worker sleeps out A's deadline instead of being woken by the new head), the run stops with:
java.lang.AssertionError: B fired at 1.003580083 s: the worker slept out A's deadline

Why Condition.awaitNanos: it is a timed wait that a signal can end early, so a worker waits for
the head's deadline OR a new, earlier head, with no busy-wait. Go's sync.Cond has no timed wait,
so in Go I'd use a time.Timer plus a wake-up channel in a select.
*/
