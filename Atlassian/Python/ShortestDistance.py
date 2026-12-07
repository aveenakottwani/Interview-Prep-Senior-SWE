import  heapq


def shortestdist_slow(graph:dict[int, list[int]], source, dest)->int:

    visited=[0] * len(graph)
    min_len=float('inf')
    def helper(node, currLen):
        nonlocal visited, min_len
        if visited[node]==1:
            return
        visited[node]=1
        if node == dest:
            min_len=min(min_len,currLen)
            return

        for adj in graph[node]:
            adjNode, weight=adj
            if visited[adjNode]==0:
                helper(adj, currLen+weight)
        visited[node]=0



def shortestdist(graph:dict[int, list[int]], source, dest)->int:
    min_cost=[float('inf')]*len(graph)
    min_cost[source]=0
    queue=[( 0,source)]

    while queue:
        cost, node=heapq.heappop(queue)
        if node==dest:
            return cost

        if min_cost[node]< cost: # outdated entry
            continue

        for adj in graph[node]:
            adjNode, weight=adj
            # min_cost[adjNode]=min(min_cost[adjNode], cost+weight)
            if cost + weight < min_cost[adjNode]:
                min_cost[adjNode] = cost + weight
                heapq.heappush(queue, (min_cost[adjNode], adjNode))
    return min_cost[dest]


# Connected, cyclic, undirected, weighted graph
#   0 -4- 1
#   |1   /2 \1
#   2 ---    3
#    \--5---/ \3
#   4 ---10--- 0   (4 is linked to 3 and to 0)
edges = [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1), (2, 3, 5), (3, 4, 3), (4, 0, 10)]
graph = {i: [] for i in range(5)}
for u, v, w in edges:
    graph[u].append((v, w))
    graph[v].append((u, w))

assert shortestdist(graph, 0, 0) == 0   # source == dest
assert shortestdist(graph, 0, 2) == 1   # direct edge
assert shortestdist(graph, 0, 1) == 3   # 0-2-1 (3) beats direct 0-1 (4)
assert shortestdist(graph, 0, 3) == 4   # 0-2-1-3 beats 0-2-3 (6)
assert shortestdist(graph, 0, 4) == 7   # 0-2-1-3-4 beats direct 0-4 (10)
assert shortestdist(graph, 4, 2) == 6   # 4-3-1-2, symmetric/undirected path
assert shortestdist(graph, 3, 0) == shortestdist(graph, 0, 3)  # symmetry
print("All tests passed")