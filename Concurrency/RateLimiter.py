"""

Implement a rate limiter that allows at most limit requests per time bucket.
Part 1: Basic Rate Limiter
check(time_bucket: int) -> bool
Time buckets are guaranteed to be non-decreasing.
Each call increments the request count for the given time bucket.
Return True if the count is within the limit; otherwise, return False.
Each time bucket has an independent request count.
Part 2: Per-Caller Rate Limiter
check(time_bucket: int, caller_id: str) -> bool
Extend the rate limiter to track requests independently for each caller within each time bucket.
Return False only when the specified caller exceeds the limit.

"""
from collections import defaultdict


class RateLimiter:

    def __init__(self, limit: int):
        self.limit = limit
        self.count = 0
        self.time_bucket = float('-inf')
        self.user_limits=defaultdict(int)

    def check2(self, time_bucket: int, caller_id: int) -> bool:
        if time_bucket > self.time_bucket:
            self.user_limits = {}  # reset for new time_bucket for all
            self.time_bucket = time_bucket
            self.user_limits[caller_id]=1
        else:
            self.user_limits[caller_id] += 1

        if self.user_limits[caller_id] <= self.limit:
            return True
        return False

    def check(self, time_bucket: int)-> bool:
        # new bucket
        if time_bucket > self.time_bucket:
            self.time_bucket = time_bucket
            self.count = 1
        # current bucket
        else:
            self.count +=1

        if self.count <= self.limit:
            return True
        return False





