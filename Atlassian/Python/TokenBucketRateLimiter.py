class TokenBucketRateLimiter:

    def __init__(self, limit:int):
        self.limit = limit
        self.last_timestamp_refill=0
        self.refill_rate=5

    def check(self, time_bucket:int):
        if self.last_timestamp_refill < time_bucket - 60:
            self.last_timestamp_refill = time_bucket
            self.tokens+=self.refill_rate



