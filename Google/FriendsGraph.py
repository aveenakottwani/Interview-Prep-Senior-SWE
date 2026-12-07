"""
Input: list of N people and a chronological log; each log entry is (timestamp, person_a, person_b, action) where action ∈ {friend}.
Return: the earliest timestamp at which all N people are in one connected component (everyone becomes a transitive friend).
Solve with union-find: process events in order, union the pair, stop when there is exactly one component.


"""


class UnionFind:
    def __init__(self, n):
        self.parent = [i for i in range(n)]
        self.parent_set=set(range(n))

    def find(self, x):
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, x, y):
        xroot = self.find(x)
        yroot = self.find(y)

        if xroot < yroot:
            self.parent[yroot] = xroot
            self.parent_set.remove(yroot)
        elif xroot > yroot:
            self.parent[xroot] = yroot
            self.parent_set.remove(xroot)


    def friends_graph(self, input:list[list[int]]):
        input.sort(key=lambda x : x[0])
        for time, friend1, friend2, in input:
            self.union(friend1, friend2)
            if len(self.parent_set) == 1:
                return time
        return -1

#    Example: ([[5, 0, 1], [1, 2, 3]], 4) -> -1
uf = UnionFind(4)
print(uf.friends_graph([[5, 0, 1], [1, 2, 3]]))
#    Example: ([[5, 0, 1], [1, 2, 1]], 3) -> 5
uf=UnionFind(3)
print(uf.friends_graph([[5, 0, 1], [1, 2, 1]]))

#    Example: ([[1, 2, 0], [1, 1, 2]], 3) -> 1
uf=UnionFind(3)
print(uf.friends_graph([[1, 2, 0], [1, 1, 2]]))