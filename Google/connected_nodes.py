#  Approach: The least time is the minimum value of the edge when traversing from A->B
#    Example: ([[5, 0, 1], [1, 2, 1]], 3) -> 5
#.    0 <--5--> 1 <---1---> 2 ,
#            so when going from (0,1) and (1,2) are connected dirrectly
#            0->2, the edge with maximum weight is 5: answer=5
#  What before how: When looking at the connection from A-> B , keep track of max edge value
#
# Plan, every part:
# Brute force plan:
#  1. Create a adjaceny map which stores the adjacency graph of connected friends and used for lookup, global maxLenEdge
#  2. adjMap[a][b] == adjMap[b][a] and connects grid[a][b]=grid[b][a]=1 (connected node==1 else 0) and assign max(adjMap[b][a],edge value)
#  3. start from the 0th node:
#  4.  for every node from 0 :
#           check  if adjMap[0][j] has a value (connected directly) , Yes skip it
#  5.                    else: traverse the connected nodes next to 0 -> dfs(source=0, dest=1)
#  6.                       check the value returned from : True -> connected indirectly, False-> can't be connected return -1
#  7.       dfs(source,dest, visited):
#  8.           visited[source]=True
#                 isConnected=False
#  9.           for connected node for adjacent[source]:
#                    if visited[connectedNode]==True :continue
#                    if grid[connectedNode][dest] ==1 :
#                         connect source and dest indirectly grid[source][dest]=1
#                         return True
#. 10.               isConnected=dfs(connectedNode,dest)
#                    if isConnected==True: connect  grid[source][dest]=1
#. 11.                  return True
#. 12.           return False
#
#Verify:
# 1. [[2,0,1], [5,[1,2]]  maxEdgeLen=max(2,5)=5
# 2. adjgraph= { 1: [{0:2}, {2:5}], 0: [{1:2}] , 2: [{1:5}]} , grid= [[1 1 0][1 1 1] [0 1 1]] connected directly or indirectly maintained in grid
#    check to see if len(adjgraph) == n: if not return -1 (There is an isolated node)
# 3. node -> i=0. (0 to n-1) node=0 source
# 4.     node j=1. (i+1, n-1) node=1 dest
# 5.      check if grid[i][j]==1 then continue  grid[0][1]!= 1
# 6.      check if grid[i][j]==0 then call dfs(source=0, dest=1)
# 7.            if dfs returns True: grid[i][j]=1 and grid[j][i]=1
# 8.            if dfs returns False: exit the code to return -1 here
# 9.     dfs(source=0, dest=1) :
#10.        visited[0]=1
# 11.       for adj_node in list of adjgraph[source]:
#  12.              check if visited[adjNode] : yes continue
# 13.               check grid[adjNode][dest]==1: Yes, grid[source][dest]=1 and return True from this dfs call
# 14.               if dfs(source=adjNode, dest) : return True -> grid[source][dest] =1 and return True
# 15.       return False

# This approach doesn't work

# Approach Union find:
# 1. Create a parent array , parent is itself, n different parents : parent[ 0 1 2] for [ 0 1 2]
# 2. Create a set of all parent_set=(1,2,3)
# 3. Sort the given logs and start from the lowest
# 4. For each node: Example: 1-2 at time 2: join 1 and 2:
#           a.parent[1]=1 , parent[2]=1 , 2 is no longer a parent remove from parent_set.
# 5. Continue with another log: Example: 0-2 at time 4: join 0 and 2
#           a. parent[0]=0 and parent[1]=0 ,  1 is no longer a parent , remove from parent_set
# 6. Check the size of the parent_set: has only one parent as there needs to be one parent for all - all are connected now at 4? return 4?
# Runtime: O(n log n)

from collections import defaultdict

# Code
def earliest_acquaintance(logs: list[list[int]], n: int) -> int:

    logs.sort(key=lambda x:x[0])

    parent=[i for i in range(n)]
    parent_set = set(parent)

    def find_parent(x):
        if parent[x] != x:
            return find_parent(parent[x])
        return x

    for log in logs:
        time, nodeA,nodeB= log
        # join A and B
        parentA = find_parent(nodeA)
        parentB = find_parent(nodeB)
        if nodeA < nodeB:
            parent[parentB]=parentA
            if parentA != parentB:
                parent_set.discard(parentB)
        else:
            parent[parentA] = parentB
            if parentA != parentB:
                parent_set.discard(parentA)

        # check parent set size
        if len(parent_set)==1:
            return time
    return -1






print(earliest_acquaintance([[1,0,1],[5,1,2]],3))
# 5
print(earliest_acquaintance([[1,0,1],[5,1,3]],4))
# -1
print(earliest_acquaintance([[1,0,1],[5,2,3]],4))
# -1
print(earliest_acquaintance([[7, 1, 0], [2, 1, 2], [4, 0, 2]], 3))
# 4
print(earliest_acquaintance([[7, 1, 0], [2, 0, 1], [4, 0, 2]], 3))
# 4
print(earliest_acquaintance([[3, 0, 1], [4, 0, 1]], 3))