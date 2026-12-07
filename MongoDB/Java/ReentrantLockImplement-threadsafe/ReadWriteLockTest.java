// . Testing the Implementation
// A simple test demonstrates concurrent access for readers and exclusive access for writers.
package org.algorithmcafe;


import org.algorithmcafe.service.CustomLock;
import org.algorithmcafe.service.InternalLock;
import org.algorithmcafe.service.impl.CustomLockImpl;

import java.util.concurrent.*;

public class CustomLockTest {

    public static void main(String[] args) throws InterruptedException {
        CustomLockTest test = new CustomLockTest();
        test.test1();
    }

    public void test1() throws InterruptedException {
        System.out.println("Running test: testRaceConditionProtection");

        CustomLock customLock = new CustomLockImpl();
        ExecutorService executorService = Executors.newFixedThreadPool(6);
        CountDownLatch latch = new CountDownLatch(6);

        // Thread for write lock that should wait until all read locks are released
        executorService.submit(() -> {
            InternalLock writeLock = customLock.writeLock();
            writeLock.lock();
            System.out.println(Thread.currentThread().getName() + " acquired write lock.");
            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            writeLock.unlock();
            System.out.println(Thread.currentThread().getName() + " released write lock.");
            latch.countDown();
        });

        // Thread for read lock
        executorService.submit(() -> {
            InternalLock readLock = customLock.readLock();
            readLock.lock();
            System.out.println(Thread.currentThread().getName() + " acquired read lock.");
            try {
                Thread.sleep(8000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            System.out.println(Thread.currentThread().getName() + " released read lock.");
            readLock.unlock();
            latch.countDown();

        });

        // Another thread for read lock
        executorService.submit(() -> {
            InternalLock readLock = customLock.readLock();
            readLock.lock();
            System.out.println(Thread.currentThread().getName() + " acquired read lock.");
            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            System.out.println(Thread.currentThread().getName() + " released read lock.");
            readLock.unlock();
            latch.countDown();

        });


        executorService.submit(() -> {
            InternalLock readLock = customLock.readLock();
            readLock.lock();
            System.out.println(Thread.currentThread().getName() + " acquired read lock.");
            try {
                Thread.sleep(5000);
            } catch (InterruptedException e) {
                throw new RuntimeException(e);
            }
            System.out.println(Thread.currentThread().getName() + " released read lock.");
            readLock.unlock();
            latch.countDown();

        });

        executorService.submit(() -> {
            InternalLock readLock = customLock.readLock();
            readLock.lock();
            System.out.println(Thread.currentThread().getName() + " acquired read lock.");

            System.out.println(Thread.currentThread().getName() + " released read lock.");
            readLock.unlock();
            latch.countDown();

        });

        executorService.submit(() -> {
            InternalLock readLock = customLock.readLock();
            readLock.lock();
            System.out.println(Thread.currentThread().getName() + " acquired read lock.");

            System.out.println(Thread.currentThread().getName() + " released read lock.");
            readLock.unlock();
            latch.countDown();

        });

        latch.await();
        executorService.shutdown();
        System.out.println("testRaceConditionProtection completed.\n");
    }}
