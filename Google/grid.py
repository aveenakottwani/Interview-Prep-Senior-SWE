"""
Given a grid, at each step,
within the same row or column,
jump to the first or last letter matching the current letter.
Determine whether it is possible to get from the top-left to the bottom-right.
input:
ab bc
xx cd
Output:
true


Example;
Input:
aa  aa
aa  aa-> True

Input:
aa bb
cc dd -> False
"""

def grid_traverse_same_letter(grid:list[list[str]]):

    rows=len(grid)
    cols= len(grid[0])
    found=False

    def helper(grid, i, j, seen):
        nonlocal found
        if i== rows-1 and j== cols-1:
            found=True
            return


        word= grid[i][j]


        match_char=word[-1]

        for dx, dy in [(i-1, j), (i+1, j), (i, j-1), (i, j+1)]:
            if 0 <= dx < rows and 0 <= dy < cols and (dx,dy) not in seen and grid[dx][dy][0]==match_char:
                seen.add((dx,dy))
                helper(grid, dx, dy, seen)
                seen.remove((dx,dy))
        return

    helper(grid, 0, 0, set())
    return found

grid=[
    ["aa", "aa"],
    ["aa", "aa"],
]
print(grid_traverse_same_letter(grid))

grid=[
    ["aa", "ab"],
    ["dd", "bc"],
]
print(grid_traverse_same_letter(grid))

grid=[
    ["aa", "cb"],
    ["dd", "bc"],
]
print(grid_traverse_same_letter(grid))


