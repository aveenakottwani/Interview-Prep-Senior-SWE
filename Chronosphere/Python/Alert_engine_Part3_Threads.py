'''
Overview:

The exercise requires you to develop an alert execution engine that executes alerts at the specified interval checks and sends notifications if alerts fire. Some engine basics:

- The alert engine is coded against an alerts client. We provide an alerts API interface and a corresponding fake client implementation below.
- One alert execution cycle involves:
  - Making an API call (query) to query the value of the metric
  - Comparing the return value against Critical thresholds
  - Determining the state of the alert
  - Make a Notify API call if the alert is in CRITICAL state
  - Make a Resolve API call if the alert is transitioning to PASS state
- Alert can be in different states based on the current value of the query and the thresholds
  - It is considered PASS if value <= critical threshold
  - It is considered CRITICAL if value > critical threshold

Part I: Basic Alert Execution with Interval

Build an alert execution engine that:
- Queries for alerts using the query_alerts API and execute them at the specified interval
- Alerts will not change over time, so only need to be loaded once at start
- The basic alert engine will send notifications whenever it sees a value that exceeds the critical threshold.


Part II:
After completing the first part, the second part was to add a repeat interval for notifications, so the notification frequency could be controlled based on the metric value.
OR
Add support for repeat intervals, so that if an alert is continuously firing it will only re-notify after the repeat interval.


Part III: Introduce Warning Threshold
Incorporate using the warn threshold in the alerting engine - now an alert can go between states PASS <-> WARN <-> CRITICAL <-> PASS.


'''


import time
from concurrent.futures import ThreadPoolExecutor


# Alert structures that are used by the alerts client.
class Alert:
    def __init__(self, name, query, interval_secs, critical_value, critical_message,warn_value=None, warn_message=""):
        self.name = name
        self.query = query
        self.interval_secs = interval_secs
        self.critical = Threshold(critical_value, critical_message)
        # Part III: with no warn threshold given, WARN is never reached
        self.warn = Threshold(critical_value if warn_value is None else warn_value, warn_message)

class Threshold:
    def __init__(self, critical_value, critical_message):
        self.value = critical_value
        self.message = critical_message


# Fake implementation of alerts client that you are free to change to help test the program.
class Client:
    def __init__(self):
        self.values = [110, 1234, 45, 62]  # the hint's readings at t0, t5, t10, t15

    def query_alerts(self):
        # alerts = [Alert("test-alert", "test-query", 5, 10, "critical message")] Interviewer gave just this one, I added 2 more
        alerts = [Alert("high-latency", "latency_ms{service=foo}", 5, 100, "latency is too high"),
                  Alert("p90-latency", "latency_ms{service=foo}", 1, 100, "latency is too high"),
                  Alert("some_alert", "latency_ms{service=foo}", 2, 100, "latency is too high")]
        return alerts

    def notify(self, alertname, message):
        print("notifying alert", alertname, message)

    def resolve(self, alertname):
        print("resolving alert", alertname)

    def query(self, query):
        ## return 111  # this could change over time in real life
        return self.values.pop(0) if self.values else 0


class AlertEngine:
    def __init__(self, client: Client, sleep=time.sleep, workers=8):
        self.client = client
        self.sleep = sleep
        self.by_interval={} # interval_secs -> [Alert]
        self.state={} # alert name -> "PASS" | "CRITICAL"
        self.last_notified = {}  # Part II: alert name -> tick of last notify; main thread only
        self.pool = ThreadPoolExecutor(max_workers=workers) # Multithreading
        for alert in client.query_alerts():
            self.by_interval.setdefault(alert.interval_secs, []).append(alert)
            self.state[alert.name] = "PASS"

    def apply(self, alert, value, tick): # main thread only, so no lock
        # value = self.client.query(alert.query) ----PARALLEL
        if value > alert.critical.value:
            new, message = "CRITICAL", alert.critical.message
        elif value > alert.warn.value:
            new, message = "WARN", alert.warn.message
        else:
            new, message = "PASS", None

        old = self.state[alert.name]
        self.state[alert.name] = new

        if new == "PASS":
            if old != "PASS":  # WARN or CRITICAL -> PASS: resolve once
                self.last_notified.pop(alert.name, None)
                self.client.resolve(alert.name)
            return

        last = self.last_notified.get(alert.name)
        if new != old or tick - last >= alert.repeat_interval_secs:  # state changed, or repeat is due
            self.last_notified[alert.name] = tick
            self.client.notify(alert.name, message)

    def run(self, seconds=None):# None = run forever
        tick=0

        while seconds is None and tick<seconds:
            due = []
            for interval, alerts in self.by_interval.items():
                if tick % interval == 0:  # this bucket is due on this tick
                    for alert in alerts:
                        due.append(alert)

            # 1. Start every query; none of these lines waits
            futures = []
            for alert in due:
                future = self.pool.submit(self.client.query, alert.query)
                futures.append(future)

            # 2. Collect the results in the same order and act on them
            for alert, future in zip(due, futures):
                value = future.result()  # waits until this query has finished
                self.apply(alert, value, tick)

            self.sleep(1)
            tick += 1

    def run2(self, seconds:int): # GIVEN seconds when alert runs
        for tick in range(seconds):
            for interval, alerts in self.by_interval.items():
                if tick % interval == 0:
                    for alert in alerts:
                        self.execute(alert)
            self.sleep(1)

"""

The hint I received

    # t0 - value is 110 -> notify
    # t5 - value is 1234 -> notify
    # t10 - value is 45 -> resolve
    # t15 - value is 62 -> [do nothing]

    # compare val to alerts[0].threshold and may call notify or resolve

"""
def main():
    AlertEngine(Client()).run(20)


if __name__ == "__main__":
    main()
