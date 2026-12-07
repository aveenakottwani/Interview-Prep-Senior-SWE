/*

Explain how to implement a delayed executor in Java.
 Provide details on handling concurrency issues and design to ensure correct task execution.
 Offer a simple design and describe thread synchronization mechanisms in Java.


https://www.1point3acres.com/interview/thread/1127946
 Please implement a Delayed Executor.
 This executor should accept a task (Function) and a delay time (in milliseconds),
  and execute the task after the specified delay time. Ensure thread safety and efficient handling of concurrent tasks.

Input
function: The function to be executed.
delay: Delay time in milliseconds as an integer.
Output
Execute the given task after the delay time.
Example
executor = DelayedExecutor()
executor.submit(print_hello, 1000)  # Print 'Hello' after 1 second
Constraints
delay should be greater than or equal to 0
Support concurrent submission of multiple tasks.

 */