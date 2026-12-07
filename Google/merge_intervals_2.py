from heapq import heappush, heappop


def assign_cars(reservations: list[tuple]) -> dict:
    heap = []

    result = {}
    used_cars = set()
    user_car_number = 0
    reservations.sort(key=lambda x:x[1])

    for reservation in reservations:
        reservation_id, pickup_time, return_time = reservation

        while heap and heap[0][0] <= pickup_time:
            time, car_number = heappop(heap)
            used_cars.add(car_number)

        if len(used_cars) == 0:
            car_number = user_car_number
            user_car_number += 1
        else:
            car_number = used_cars.pop()

        heappush(heap, (return_time, car_number))
        result[reservation_id] = car_number

    return result


print(assign_cars([("a", 0, 30), ("b", 5, 10), ("c", 15, 20)]))
print(assign_cars([ ("c", 15, 20),("b", 5, 10), ("a", 0, 30)]))
print(assign_cars([("a", 0, 10), ("b", 5, 10), ("c", 15, 20)]))
