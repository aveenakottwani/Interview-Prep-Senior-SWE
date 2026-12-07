"""


Write two functions. Given one node:

total_size(node) returns the total size of that node
and everything under it.
largest_files(node, k) returns the sizes of the k largest files under it,
largest first. If there are fewer than k files, return them all.



def total_size(node: dict) -> int:



def largest_files(node: dict, k: int) -> list[int]:



Example 1. total_size({"class": "file", "size": 10}) returns 10.

Example 2.
For {"class": "directory", "contains": [{"class": "file", "size": 3},
 {"class": "file", "size": 4}]},
  total_size returns 7 and largest_files(node, 1) returns [4].

"""
from collections import deque
from heapq import heappush, heappop




def total_size(node: dict) -> int:
    if node["class"] == "file":
        return node["size"]

    if node["class"] == "directory":
        size=0
        for child in node["contains"]:
            size+=total_size(child)
    return size




def largest_files(node: dict, k: int) -> list[int]:
    if node["class"] == "file":
        return [node["size"]]

    if node["class"] == "directory":

        heap=[]
        queue=deque([node])

        while queue:

            n = queue.popleft()

            if n["class"] == "file":
                heappush(heap,n["size"])
                if len(heap)>k:
                    heappop(heap)

            elif n["class"] == "directory":
                for child in n["contains"]:
                    queue.append(child)
        heap.reverse()
        return heap

print(total_size({"class": "file", "size": 10}))
# 10
print(largest_files({"class": "file", "size": 10},1))
# [10]
print(total_size({"class": "directory", "contains": [{"class": "directory", "contains": [{"class": "file", "size": 2},
 {"class": "file", "size": 3}]},
 {"class": "file", "size": 4}]}))
# 9
print(largest_files({"class": "directory", "contains": [{"class": "directory", "contains": [{"class": "file", "size": 2},
 {"class": "file", "size": 3}]},
 {"class": "file", "size": 4}]}, 2))
# [4,3]

print(total_size({"class": "directory", "contains": [{"class": "file", "size": 3},
 {"class": "file", "size": 4}]}))
# 7
print(largest_files({"class": "directory", "contains": [{"class": "file", "size": 3},
 {"class": "file", "size": 4}]}, 2))
# [4,3]

