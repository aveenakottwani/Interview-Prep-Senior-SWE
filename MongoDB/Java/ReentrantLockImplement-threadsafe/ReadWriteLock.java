package org.algorithmcafe;

import java.util.concurrent.Semaphore;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicBoolean;


// The CustomLock interface defines the contract for acquiring read and write locks.
public interface CustomLock {
    InternalLock readLock();
    InternalLock writeLock();
}
// The implementation uses a shared context (LockContext) for managing lock states.
public class CustomLockImpl implements CustomLock {
    private final InternalLock readLock;
    private final InternalLock writeLock;
    public CustomLockImpl() {
        LockContext lockContext = new LockContext();
        readLock = new ReadLockImpl(lockContext);
        writeLock = new WriteLockImpl(lockContext);
    }
    @Override
    public InternalLock readLock() {
        return readLock;
    }
    @Override
    public InternalLock writeLock() {
        return writeLock;
    }
}

//LockContext maintains the shared state required for synchronization.

public class LockContext {
    public final Semaphore writeLock;
    public final AtomicInteger readLockInUseCount;
    public LockContext() {
        this.writeLock = new Semaphore(1);
        this.readLockInUseCount = new AtomicInteger(0);
    }
}

// The ReadLockImpl ensures multiple readers can access the resource concurrently unless a writer holds the lock.

public class ReadLockImpl implements InternalLock {
    private LockContext lockContext;
    private AtomicBoolean isWriteLockHoldByReadLock;
    public ReadLockImpl(LockContext lockContext) {
        this.lockContext = lockContext;
        this.isWriteLockHoldByReadLock = new AtomicBoolean(false);
    }
    @Override
    public void lock() {
        synchronized (this) {
            if (!isWriteLockHoldByReadLock.get()) {
                try {
                    lockContext.writeLock.acquire();
                } catch (InterruptedException e) {
                    throw new RuntimeException(e);
                }
                isWriteLockHoldByReadLock.set(true);
            }
            lockContext.readLockInUseCount.getAndIncrement();
        }
    }
    @Override
    public void unlock() {
        synchronized (this) {
            lockContext.readLockInUseCount.getAndDecrement();
            if (lockContext.readLockInUseCount.get() == 0) {
                lockContext.writeLock.release();
            }
        }
    }
}

//The WriteLockImpl ensures exclusive access to the resource.
public class WriteLockImpl implements InternalLock {
    private LockContext lockContext;
    public WriteLockImpl(LockContext lockContext) {
        this.lockContext = lockContext;
    }
    @Override
    public void lock() {
        synchronized (this) {
            try {
                lockContext.writeLock.acquire();
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            while (lockContext.readLockInUseCount.get() != 0) {
                // Wait for all readers to release their locks
            }
        }
    }
    @Override
    public void unlock() {
        synchronized (this) {
            lockContext.writeLock.release();
        }
    }
}
