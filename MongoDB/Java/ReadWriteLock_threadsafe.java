public class CustomReadWriteLock {

    private int readers = 0;
    private int writers = 0;
    private int writeRequests = 0;

    /**
     * Acquires the read lock.
     * Blocks if there is an active writer or if a thread has requested to write.
     */
    public synchronized void lockRead() throws InterruptedException {
        // Prioritize waiting writers to prevent write starvation
        while (writers > 0 || writeRequests > 0) {
            wait();
        }
        readers++;
    }

    /**
     * Releases the read lock.
     */
    public synchronized void unlockRead() {
        readers--;
        // Notify all waiting threads (either waiting readers or waiting writers)
        notifyAll();
    }

    /**
     * Acquires the write lock exclusively.
     * Blocks if there are active readers or an active writer.
     */
    public synchronized void lockWrite() throws InterruptedException {
        writeRequests++;

        // Wait until there are no active readers and no active writers
        while (readers > 0 || writers > 0) {
            wait();
        }

        writeRequests--;
        writers++;
    }

    /**
     * Releases the exclusive write lock.
     */
    public synchronized void unlockWrite() {
        writers--;
        // Notify all waiting threads to re-evaluate conditions
        notifyAll();
    }
}