from collections import defaultdict, deque


def catchTomJerry(nodes:int, edges:list[list[int]],tomPos:int, jerryPos:int)-> int:

    if tomPos == jerryPos: return 0

    adjGraph=defaultdict(set)
    for edge in edges:
        adjGraph[edge[0]].add(edge[1])
        adjGraph[edge[1]].add(edge[0])

    distJerry=[float('inf')] * nodes
    distTom=[float('inf')] * nodes

    distJerry[jerryPos]=0
    queue=deque([(jerryPos, 0)])

    while queue:
        node, dist = queue.popleft()
        for neighbor in adjGraph[node]:
            if  dist+1 < distJerry[neighbor]:
                distJerry[neighbor]=dist+1;
                queue.append((neighbor, dist+1))

    distTom[tomPos] = 0
    queue = deque([(tomPos, 0)])

    while queue:
        node, dist = queue.popleft()
        for neighbor in adjGraph[node]:
            if dist + 1 < distTom[neighbor]:
                distTom[neighbor] = dist + 1;
                queue.append((neighbor, dist + 1))

    bestDist=[]
    for i in range(nodes):
        if distJerry[i] <= distTom[i]:
            bestDist.append((i,distTom[i]-distJerry[i]))
    bestDist.sort(key=lambda x: x[1])

    return bestDist[0][1]




print(catchTomJerry(4, [[0,3], [0,1],[1,2],[2,3]],3,0))# == 1
#1