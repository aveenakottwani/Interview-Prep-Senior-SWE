import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;
import java.util.function.*;

// RunClass comes first: `java OrderedCode.java` runs the main of the first class in the file.
class RunClass {
    // Small stand-ins for JUnit's assertions, so the file runs with plain `java OrderedCode.java`.
    static void assertEquals(Object expected, Object actual) {
        if (!Objects.equals(expected, actual)) throw new AssertionError("expected " + expected + " but got " + actual);
    }

    interface ThrowingRunnable { void run() throws Throwable; }

    static <T extends Throwable> T assertThrows(Class<T> type, ThrowingRunnable code) {
        try {
            code.run();
        } catch (Throwable t) {
            if (type.isInstance(t)) return type.cast(t);
            throw new AssertionError("expected " + type.getSimpleName() + " but got " + t, t);
        }
        throw new AssertionError("expected " + type.getSimpleName() + " but nothing was thrown");
    }
    static void testOrderBaton_reverseorder() {
        OrderedBaton orderedBaton = new OrderedBaton();
        Queue<String> out = new ConcurrentLinkedQueue<>();

        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<?> c = pool.submit(() -> {
                orderedBaton.third(() -> out.add("C"));
                return null;
            });
            Thread.sleep(50);                       // make sure third() is really waiting first
            Future<?> b = pool.submit(() -> {
                orderedBaton.second(() -> out.add("B"));
                return null;
            });
            Thread.sleep(50);
            Future<?> a = pool.submit(() -> {
                orderedBaton.first(() -> out.add("A"));
                return null;
            });
            for (Future<?> f : List.of(a, b, c)) f.get(2, TimeUnit.SECONDS);   // a hang fails, not freezes
            System.out.println(List.of(out));
            assertEquals(List.of("A", "B", "C"), new ArrayList<>(out));
        } catch (ExecutionException e) {
            throw new RuntimeException(e);
        } catch (TimeoutException | InterruptedException e) {
            throw new RuntimeException(e);
        }
    }

    // If first's emit throws: its caller sees the error, and the turn still passes on, so B and C still run.
    static void testOrderBaton_firstThrows() throws Exception {
        OrderedBaton baton = new OrderedBaton();
        Queue<String> out = new ConcurrentLinkedQueue<>();

        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<?> c = pool.submit(() -> {
                baton.third(() -> out.add("C"));
                return null;
            });
            Future<?> b = pool.submit(() -> {
                baton.second(() -> out.add("B"));
                return null;
            });
            Thread.sleep(50);                                   // B and C are waiting for their turn
            Future<?> a = pool.submit(() -> {
                baton.first(() -> {
                    throw new IllegalStateException("boom");
                });
                return null;
            });

            // 1. The caller of first() gets the exception, wrapped by the Future in ExecutionException.
            ExecutionException e = assertThrows(ExecutionException.class, () -> a.get(2, TimeUnit.SECONDS));
            assertEquals("boom", e.getCause().getMessage());

            // 2. B and C still run. If the turn were lost, these get() calls would throw TimeoutException.
            b.get(2, TimeUnit.SECONDS);
            c.get(2, TimeUnit.SECONDS);
            System.out.println(List.of(out));
            assertEquals(List.of("B", "C"), new ArrayList<>(out));

            // 3. The baton still works: a whole new round runs in order.
            Future<?> a2 = pool.submit(() -> {
                baton.first(() -> out.add("A"));
                return null;
            });
            Future<?> b2 = pool.submit(() -> {
                baton.second(() -> out.add("B"));
                return null;
            });
            Future<?> c2 = pool.submit(() -> {
                baton.third(() -> out.add("C"));
                return null;
            });
            for (Future<?> f : List.of(a2, b2, c2)) f.get(2, TimeUnit.SECONDS);
            System.out.println(List.of(out));
            assertEquals(List.of("B", "C", "A", "B", "C"), new ArrayList<>(out));
        }
    }

    static void testOrderBaton_multipleCalls() {
        OrderedBaton orderedBaton = new OrderedBaton();
        Queue<String> out = new ConcurrentLinkedQueue<>();
        List<Future<?>> listofFuture = new ArrayList<>();

        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 5; i++) {
                listofFuture.add(pool.submit(() -> {
                    orderedBaton.third(() -> out.add("C"));
                    return null;
                }));
            }
            Thread.sleep(50);                       // make sure third() is really waiting first
            for (int i = 0; i < 5; i++) {
                listofFuture.add(pool.submit(() -> {
                    orderedBaton.second(() -> out.add("B"));
                    return null;
                }));
            }
            Thread.sleep(50);
            for (int i = 0; i < 5; i++) {
                listofFuture.add(pool.submit(() -> {
                    orderedBaton.first(() -> out.add("A"));
                    return null;
                }));
            }
            for (Future<?> f : listofFuture) f.get(2, TimeUnit.SECONDS);   // a hang fails, not freezes
            System.out.println(List.of(out));
            assertEquals(List.of("A", "B", "C",
                    "A", "B", "C",
                    "A", "B", "C",
                    "A", "B", "C",
                    "A", "B", "C"
            ), new ArrayList<>(out));
        } catch (ExecutionException e) {
            throw new RuntimeException(e);
        } catch (TimeoutException | InterruptedException e) {
            throw new RuntimeException(e);
        }

    }


    static void testOrderCondition_reverseorder() {
        OrderedCondition orderedCondition = new OrderedCondition();
        Queue<String> out = new ConcurrentLinkedQueue<>();

        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<?> c = pool.submit(() -> {
                orderedCondition.third(() -> out.add("C"));
                return null;
            });
            Thread.sleep(50);                       // make sure third() is really waiting first
            Future<?> b = pool.submit(() -> {
                orderedCondition.second(() -> out.add("B"));
                return null;
            });
            Thread.sleep(50);
            Future<?> a = pool.submit(() -> {
                orderedCondition.first(() -> out.add("A"));
                return null;
            });
            for (Future<?> f : List.of(a, b, c)) f.get(2, TimeUnit.SECONDS);   // a hang fails, not freezes
            System.out.println(List.of(out));
            assertEquals(List.of("A", "B", "C"), new ArrayList<>(out));
        } catch (ExecutionException e) {
            throw new RuntimeException(e);
        } catch (TimeoutException | InterruptedException e) {
            throw new RuntimeException(e);
        }
    }

    static void testorderedCondition_multipleCalls() {
        OrderedCondition orderedCondition = new OrderedCondition();
        Queue<String> out = new ConcurrentLinkedQueue<>();
        List<Future<?>> listofFuture = new ArrayList<>();

        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 5; i++) {
                listofFuture.add(pool.submit(() -> {
                    orderedCondition.third(() -> out.add("C"));
                    return null;
                }));
            }
            Thread.sleep(50);                       // make sure third() is really waiting first
            for (int i = 0; i < 5; i++) {
                listofFuture.add(pool.submit(() -> {
                    orderedCondition.second(() -> out.add("B"));
                    return null;
                }));
            }
            Thread.sleep(50);
            for (int i = 0; i < 5; i++) {
                listofFuture.add(pool.submit(() -> {
                    orderedCondition.first(() -> out.add("A"));
                    return null;
                }));
            }
            for (Future<?> f : listofFuture) f.get(2, TimeUnit.SECONDS);   // a hang fails, not freezes
            System.out.println(List.of(out));
            assertEquals(List.of("A", "B", "C",
                    "A", "B", "C",
                    "A", "B", "C",
                    "A", "B", "C",
                    "A", "B", "C"
            ), new ArrayList<>(out));
        } catch (ExecutionException e) {
            throw new RuntimeException(e);
        } catch (TimeoutException | InterruptedException e) {
            throw new RuntimeException(e);
        }

    }

    public static void main(String[] args) throws Exception {
        testOrderBaton_reverseorder();
        testOrderBaton_multipleCalls();
        testOrderBaton_firstThrows();

        testOrderCondition_reverseorder();
        testorderedCondition_multipleCalls();
    }
}

// Part 1, version 1: batons. Any primitive except a lock and condition (latches, semaphores, queues).

class OrderedBaton {

    private final Semaphore first = new Semaphore(1);
    private final Semaphore second = new Semaphore(0);
    private final Semaphore third = new Semaphore(0);


    public OrderedBaton() {
    }

    public void first(Runnable emit) throws InterruptedException {
        try {
            first.acquire();
            emit.run();
        } catch (InterruptedException e) {
            throw new RuntimeException(e);
        } finally {
            second.release();
        }
    }

    public void second(Runnable emit) throws InterruptedException {
        try {
            second.acquire();

            emit.run();
        } catch (InterruptedException e) {
            throw new RuntimeException(e);
        } finally {
            third.release();
        }

    }

    public void third(Runnable emit) throws InterruptedException {
        try {
            third.acquire();
            emit.run();
        } catch (InterruptedException e) {
            throw new RuntimeException(e);
        } finally {
            first.release();
        }
    }
}

// Part 1, version 2: one lock and one condition over a stage counter (or synchronized with wait and notifyAll).
class OrderedCondition {

    private final Lock lock = new ReentrantLock();
    private final Condition condition = lock.newCondition();
    private int stage;
    private boolean broken = false;

    OrderedCondition() {
        stage = 0;

    }

    public void first(Runnable emit) throws InterruptedException {
        lock.lock();
        try {
            try {
                while (stage != 0 && !broken) {
                    condition.await();
                }
            } catch (InterruptedException e) {   // cancelled while waiting
                broken = true;
                condition.signalAll();          // wake everyone so they see broken
                throw e;
            }

            if (broken) {
                throw new IllegalStateException("cycle broken: an earlier stage was cancelled");
            }

            try {
                emit.run();
            } finally {
                stage = (stage + 1) % 3;                   // the turn passes on even if emit threw
                condition.signalAll();
            }
        } finally {
            lock.unlock();
        }

    }

    public void second(Runnable emit) throws InterruptedException {
        lock.lock();
        try {
            try {
                while (stage != 1 && !broken) {
                    condition.await();
                }
            } catch (InterruptedException e) {   // cancelled while waiting
                broken = true;
                condition.signalAll();          // wake everyone so they see broken
                throw e;
            }

            if (broken) {
                throw new IllegalStateException("cycle broken: an earlier stage was cancelled");
            }

            try {
                emit.run();
            } finally {
                stage = (stage + 1) % 3;                  // the turn passes on even if emit threw
                condition.signalAll();
            }
        } finally {
            lock.unlock();
        }
    }

    public void third(Runnable emit) throws InterruptedException {
        lock.lock();
        try {
            try {
                while (stage != 2 && !broken) {
                    condition.await();
                }
            } catch (InterruptedException e) {   // cancelled while waiting
                broken = true;
                condition.signalAll();          // wake everyone so they see broken
                throw e;
            }

            if (broken) {
                throw new IllegalStateException("cycle broken: an earlier stage was cancelled");
            }

            try {
                emit.run();
            } finally {
                stage = (stage + 1) % 3;                 // the turn passes on even if emit threw
                condition.signalAll();
            }
        } finally {
            lock.unlock();
        }
    }
}

record Line(int cycle, String text) {
}

// Part 2: continuous streams. Sources are 0 (A), 1 (B), 2 (C).
class Processor {

    private final Lock lock = new ReentrantLock();
    private final Condition condition = lock.newCondition();
    private boolean closed = false;
    private final int capacity;
    private int turn = 0;
    private final HashMap<Integer, ArrayDeque<Line>> srcQueue = new HashMap<Integer, ArrayDeque<Line>>();
    private BiConsumer<Integer, Line> process;
    private final Thread consumer;

    private Throwable failure = null;

    Processor(int bufferPerSource, BiConsumer<Integer, Line> process) {
        this.capacity = bufferPerSource;
        this.consumer = new Thread(this::runConsumer, "processor-consumer");
        for (int i = 0; i < 3; i++) {
            srcQueue.put(i, new ArrayDeque<Line>(bufferPerSource));
        }
        this.process = process;
        runConsumer();
    }

    // Skip rule: move turn to the next non-empty queue. False if all are empty. Caller holds the lock.
    private boolean advanceToNonEmpty() {
        for (int checked = 0; checked < 3; checked++) {
            if (!srcQueue.get(turn).isEmpty()) return true;
            turn = (turn + 1) % 3;
        }
        return false;
    }

    private void runConsumer() {
        while (true) {
            Line consumeLine;
            int consumeSrc;
            lock.lock();
            try {
                ArrayDeque<Line> currentQueue = srcQueue.get(turn);
                try {
                    while (currentQueue.isEmpty() && !closed) {
                        condition.await();
                    }
                } catch (InterruptedException e) {
                    failure = e;
                    condition.signalAll();
                    return;
                }

                if (closed && !advanceToNonEmpty()) // interrupted
                {
                    return; // all queues drained
                }

                consumeLine = currentQueue.pollFirst();
                consumeSrc = turn;
                turn = (turn + 1) % 3;
                condition.signalAll(); // consumed 1, a producer may be waiting for space
            } finally {
                lock.unlock();
            }

            try {
                process.accept(consumeSrc, consumeLine);
            } catch (Throwable t) {          //  fail-fast
                lock.lock();
                try {
                    failure = t;
                    condition.signalAll();
                } finally {
                    lock.unlock();
                }
                return;
            }


        }
    }

    void submit(int src, Line line) throws InterruptedException {
        lock.lock();
        try {
            ArrayDeque currentQueue = srcQueue.get(src);

                while (currentQueue.size() == capacity && !closed && failure == null) {
                    condition.await();// wait until item in queue or src turn
                }

            if (failure != null) throw new IllegalStateException("processor failed", failure);
            if (closed) throw new IllegalStateException("processor closed");

            currentQueue.addLast(line);
            condition.signalAll();// Added 1 producer, 1 consumer awake


        } finally {
            lock.unlock();

        }
    }

    void close() throws InterruptedException {

        lock.lock();
        try {
            closed = true;
            condition.signalAll();       //  signal while holding the lock
        } finally {
            lock.unlock();
        }
        consumer.join();               //  return only after the consumer has exited
        if (failure != null) {         // safe to read: join() happens-before
            throw new IllegalStateException("processor failed", failure);
        }
    }
}

// Part 3: a source fails and recovers.
class FTProcessor {
    FTProcessor(int bufferPerSource, long epochMs, long periodMs, long graceMs,
                BiConsumer<Integer, Line> process, BiConsumer<Integer, Integer> skipped) {
    }

    void submit(int src, Line line) throws InterruptedException {
    }

    void closeSource(int src) throws InterruptedException {
    }

    void awaitDone() throws InterruptedException {
    }
}
