

"""


Find the Safest Path in a Grid

You are given a 0-indexed 2D matrix grid of size n x n, where (r, c) represents:

A cell containing a thief if grid[r][c] = 1
An empty cell if grid[r][c] = 0

You are initially positioned at cell (0, 0). In one move, you can move to any adjacent cell in the grid, including cells containing thieves.

The safeness factor of a path on the grid is defined as the minimum Manhattan distance from any cell in the path to any thief in the grid.

Return the maximum safeness factor of all paths leading to cell (n - 1, n - 1).

An adjacent cell of cell (r, c) is one of the cells (r, c + 1), (r, c - 1), (r + 1, c) and (r - 1, c), if it exists.

The Manhattan distance between two cells (a, b) and (x, y) is equal to |a - x| + |b - y|, where |val| denotes the absolute value of val.

'''
Input: grid = [[0,0,0,1],[0,0,0,0],[0,0,0,0],[1,0,0,0]]
Output: 2
Explanation: The path depicted in the picture above has a safeness factor of 2 since:
- The closest cell of the path to the thief at cell (0, 3) is cell (1, 2). The distance between them is | 0 - 1 | + | 3 - 2 | = 2.
- The closest cell of the path to the thief at cell (3, 0) is cell (3, 2). The distance between them is | 3 - 3 | + | 0 - 2 | = 2.
It can be shown that there are no other paths with a higher safeness factor.


"""
import heapq
from collections import deque
def maximum_safeness_factor(grid: list[list[int]]) -> int:
    if len(grid) == 0: return 0

    rows = len(grid)
    cols = len(grid[0])

    nearest_cell_dist = deque()  # store thieves
    for i in range(rows):
        for j in range(cols):
            if grid[i][j] == 1:
                nearest_cell_dist.append((i, j))

    # BFs on all the thieves

    preprocess_grid = [[(-1)] * cols for _ in range(rows)]

    for thief in nearest_cell_dist:
        x,y=thief
        preprocess_grid[x][y]=0

    level=1
    while nearest_cell_dist:
        level_cells=len(nearest_cell_dist)

        for i in range(level_cells):

            (x, y) = nearest_cell_dist.popleft()


            for dx, dy in [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]:
                if 0 <= dx < rows and 0 <= dy < cols and preprocess_grid[dx][dy] == -1:
                    preprocess_grid[dx][dy]= level
                    nearest_cell_dist.append((dx,dy))
        level+=1

    visited = set()
    visited.add((0, 0))
    queue=[(-preprocess_grid[0][0], (0,0))]

    result=float('-inf')


    while queue:
        min_dist, next_cell= heapq.heappop(queue)

        x,y= next_cell

        if x == (rows-1) and y == (cols-1):
            return -min_dist


        for dx, dy in [[x-1,y], [x+1,y], [x,y-1], [x,y+1]]:
            if 0<=dx<rows and 0<=dy<cols and (dx,dy) not in visited:
                visited.add((dx,dy))
                dist=min(-min_dist,preprocess_grid[dx][dy])
                heapq.heappush(queue, (-dist, (dx,dy)))
                # visited.remove((dx,dy))

    return 0

"""
[
[3, 2, 1, 0], 
[2, 3, 2, 1],
[1, 2, 3, 2], 
[0, 1, 2, 3]]
"""


print(maximum_safeness_factor([[0,0,0,1],[0,0,0,0],[0,0,0,0],[1,0,0,0]]))
#2

print(maximum_safeness_factor([[0,1],[0,1]]))
# 1












