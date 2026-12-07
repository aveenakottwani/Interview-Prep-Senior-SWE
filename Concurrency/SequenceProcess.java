import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.*;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;
import java.io.*;
import java.util.*;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.Semaphore;


/*

We have three subsystems, Auth, Billing and Shipping, running concurrently. Each produces a log line. Downstream, we need them processed in order: Auth, then Billing, then Shipping. Write a processor with First(emit), Second(emit), Third(emit). Three goroutines call them in any order, at any time. emit must run in A, B, C order.




s1=1
s2, s3=0

acq s1
First(emit) - s1
rel s2

acq s2
Second(emit) - s2
rel s3

acq s3
Third(emit) - s3
rel s1

3,2,1


3-> blocked
2-> blocked
1-> run. -> 2 run -> 3





 */
class LogSystem{

    private Semaphore s1;
    private Semaphore s2;
    private Semaphore s3;
    private Lock lock;


    public LogSystem(){
        s1 = new Semaphore(1);
        s2 = new Semaphore(0);
        s3 = new Semaphore(0);
        lock= new ReentrantLock();
    }

    private void emitLog(String log){
        System.out.println(log);
    }


    public void emitFirst(String log) throws InterruptedException {
        this.s1.acquire();
        emitLog(log);
        this.s2.release();
    }

    public void emitSecond(String log) throws InterruptedException{
        this.s2.acquire();
        emitLog(log);
        this.s3.release();
    }


    public void emitThird(String log) throws InterruptedException{
        this.s3.acquire();
        emitLog(log);
        this.s1.release();
    }

}


/*
Followup: Different speed, auth faster than shipping

Semaphores dont work - use cases

*/

class SequenceProcess {
    void main(String[] args) throws InterruptedException {
        LogSystem logger = new LogSystem();
        // Test 1: Reverse order
        Thread t1=new Thread(()-> {
            try {
                logger.emitThird("Shipping");
            } catch (InterruptedException e) {
                // TODO Auto-generated catch block
                e.printStackTrace();
            }
        });
        t1.start();


        Thread t2=new Thread(()-> {
            try {
                logger.emitSecond("Billing");
            } catch (InterruptedException e) {
                // TODO Auto-generated catch block
                e.printStackTrace();
            }
        });
        t2.start();


        Thread t3=new Thread(()-> {
            try {
                logger.emitFirst("Auth");
            } catch (InterruptedException e) {
                // TODO Auto-generated catch block
                e.printStackTrace();
            }
        });
        t3.start();


        t3.join();
        t2.join();
        t1.join();

        testMultipleAnyOrder();
    }


    static void testMultipleAnyOrder(){
        LogSystem logger = new LogSystem();

        ExecutorService pool = Executors.newFixedThreadPool(15);

        List<Future<?>> results = new ArrayList<>();

        for(int i=0; i < 5; i++){
            results.add(pool.submit(()-> {
                try {
                    logger.emitThird("Shipping");
                } catch (InterruptedException e) {
                    // TODO Auto-generated catch block
                    e.printStackTrace();
                }
            }));
        }

        for(int i=0; i < 5; i++){
            results.add(pool.submit(()-> {
                try {
                    logger.emitSecond("Billing");
                } catch (InterruptedException e) {
                    // TODO Auto-generated catch block
                    e.printStackTrace();
                }
            }));
        }

        for(int i=0; i < 5; i++){
            results.add(pool.submit(()-> {
                try {
                    logger.emitFirst("Auth");
                } catch (InterruptedException e) {
                    // TODO Auto-generated catch block
                    e.printStackTrace();
                }
            }));
        }


        for(Future<?> future: results){
            try{
                future.get();
            } catch (ExecutionException | InterruptedException e){
                e.printStackTrace();
            }
        }

        pool.close();
    }
}

