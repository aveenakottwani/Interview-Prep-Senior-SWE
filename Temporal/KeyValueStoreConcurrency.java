import java.util.concurrent.*;

public class KeyValueStoreConcurrency {
    public final ConcurrentHashMap<String, CompletableFuture<String>> keyInflight=new ConcurrentHashMap<>();
    public final ExecutorService exec =Executors.newCachedThreadPool();
    public static String getRandomValue(String key) throws InterruptedException {

        Thread.sleep(100_000_000);
        return "key-"+System.nanoTime();
    }
    KeyValueStoreConcurrency(){}

    public String getValue(String key) throws ExecutionException, InterruptedException {

        CompletableFuture<String> future = new CompletableFuture<>();

        CompletableFuture<String> existing = keyInflight.putIfAbsent(key, future);

        if (existing == null) {

            existing=future;
            exec.execute(() -> {
                try {
                    String result = getRandomValue(key);
                    future.complete(result);
                } catch (InterruptedException e) {
                    throw new RuntimeException(e);
                } catch (RejectedExecutionException e){
                    keyInflight.remove(key,future);
                    future.completeExceptionally(e);
                }
            });

        }
        return existing.get();
    }
}
