"""

Given an integer array prices where prices[i] is the stock price on day i.
You may buy on one day and sell on a later day (buy index must be strictly less than sell index). Return the buy and sell indices (0-based) that yield the maximum profit.

Unlike the classic problem, you must return the indices rather than the profit.

If no positive profit is possible, output -1 -1.
If several answers yield the same profit,
return the one with the smallest buy index (then the smallest sell index).
Input: first line is n; second line has n integers (the prices). Output: two integers, buy index and sell index, separated by a space.

Constraints: 1 <= n <= 10^5, 0 <= prices[i] <= 10^4.

Example: Input:

6
7 1 5 3 6 4
  1     4
Output:
1 4


Example:
Input: 5 4 3 2 1
"""


def buy_sell(prices:list[int])-> list[int]:

    max_profit=0
    max_index=-1
    min_price=float('inf')
    min_index=-1

    for i, price in enumerate(prices):
        if price<min_price:
            min_price=price

            min_index=i
        elif price - min_price > max_profit:
            max_profit=price - min_price
            max_index=i

    return [min_index,max_index] if max_index != -1 else [-1,-1]


print(buy_sell([7,1,5,3,6,4]))
# [1,4]
print(buy_sell([5,4,3,2,1]))








