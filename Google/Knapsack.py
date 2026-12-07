"""
There are n item types.
Type i contains quantity[i] items,
each worth value[i].
Every individual item weighs exactly 1.

A knapsack has weight capacity W.
Each item may be selected at most once and cannot be divided.
The knapsack does not have to be filled.
Return the maximum total value obtainable.

Input Format
The first line contains two integers, n W.
Each of the next n lines contains two integers, quantity[i] value[i].
Output Format
Print the maximum total value.

Constraints
The original post did not specify numerical limits. The following limits are added to make this version executable:

1 <= n <= 200000
0 <= W <= 10^14
0 <= quantity[i], value[i] <= 10^9
Use an integer type large enough to hold the result.
Example
Input:

3 4
3 10
2 5
5 1
Output:

35
Explanation: Take three items of the first type and one item of the second type.
 Their total weight is 4 and their total value is 35.

Complexity Requirements
Do not expand the input into individual items. First provide an O(n log n) solution, then cconsider an expected O(n) solution.

"""
from functools import lru_cache


def knapsack(W, n, quantity, value):
    @lru_cache(maxsize=None)
    def helper(selected:int, i:int):
        if n==i or selected ==0:
            return 0
        max_value=helper(selected, i+1) # skip this ith type

        for j in range(quantity[i]):
            selected-=1
            max_value=max(max_value, (j+1)*value[i] + helper(selected, i+1))
            if selected == 0:
                break
        return max_value
    return helper(selected=W, i=0)
n=3
W=4
quantity=[3,2,5]
value=[10,5,1]
print(knapsack(W,n,quantity,value))
n=4
W=4
quantity=[2,3,2,5]
value=[3,10,5,1]
print(knapsack(W,n,quantity,value))

