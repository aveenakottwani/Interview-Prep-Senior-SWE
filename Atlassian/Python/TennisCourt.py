import heapq

def assign_courts(bookings):
    heap, plan, n = [], {}, 0                 # heap: (free_at, court)
    for bid, s, f in sorted(bookings, key=lambda b: (b[1], b[2])):
        if heap and heap[0][0] <= s:          # earliest-free court is free: reuse it
            _, court = heapq.heappop(heap)
        else:
            n += 1
            court = n
        plan[bid] = court
        heapq.heappush(heap, (f, court))
    return plan, n



def assign_courts2(bookings, maint):
    heap, plan, n = [], {}, 0
    for bid, s, f in sorted(bookings, key=lambda b: (b[1], b[2])):
        if heap and heap[0][0] <= s:
            _, court = heapq.heappop(heap)
        else:
            n += 1
            court = n
        plan[bid] = court
        heapq.heappush(heap, (f + maint, court))   # only line that changes: maintenance after each booking
    return plan, n



def assign_courts3(bookings, usage_limit, maint):
    heap, usage, plan, n = [], {}, {}, 0
    for bid, s, f in sorted(bookings, key=lambda b: (b[1], b[2])):
        if heap and heap[0][0] <= s:
            _, court = heapq.heappop(heap)
        else:
            n += 1
            court = n
            usage[court] = 0
        plan[bid] = court
        usage[court] += f - s
        if usage[court] >= usage_limit:            # limit reached: maintenance, usage resets
            ready, usage[court] = f + maint, 0
        else:
            ready = f
        heapq.heappush(heap, (ready, court))
    return plan, n