"""


The problem
You play a sequence of piano notes with one hand. Each note is a key position, a whole number.
The hand covers every key from its lowest key up to k keys higher, so with k = 4 the hand covers five keys,
 such as keys 1 to 5.
 The hand can start anywhere, and the notes are played in the order given.
When the next note is outside the keys the hand covers, the hand must move.
 Count the fewest moves needed to play every note.

Part 1. min_hand_moves(notes, k) returns the fewest moves.

Part 2. hand_groups(notes, k) returns the notes played at each hand position, in order: one list for the first position, then one list for each position after a move. With the fewest moves, the number of lists is the number of moves plus one.

def min_hand_moves(notes: list[int], k: int) -> int:

def hand_groups(notes: list[int], k: int) -> list[list[int]]:
Example 1. min_hand_moves([1, 2, 3, 4, 5], 4) returns 0: a hand on keys 1 to 5 plays them all.

Example 2. min_hand_moves([5, 9, 1], 4) returns 1: a hand on keys 5 to 9 plays 5 and 9, then moves once to play 1. hand_groups([5, 9, 1], 4) returns [[5, 9], [1]].

An empty list of notes needs no moves and has no groups. Constraints: up to 100,000 notes, 0 <= k <= 10**9, and key positions from 1 to 10**9.

The follow-up
One candidate was then asked which finger plays each note. In three or four sentences, say what you would need to know about the hand, and what your code would keep to answer it.


[1,3,2]
1, 3 (1,5), 2(1,5)


5, 9(5,9) , 1 (1,5)
          5 6 7 8 9
          5 6 7 8 9
  1 2 3 4 5


  (1,5)0        (5,9) 0
  (5,9) 1       (5,9) 0
  (1,5)=2        (1,5) =1





5,1,9

1 2 3 4 5
1 2 3 4 5
        5 6 7 8 9

1,15,10,2

(1,5) 0
(11,15)1              (15,19)1
(10,14) 2  (6,10)2
(2,6)3   (1,5)3

1 2 3 4 5
          10 11 12 13 14
             11 12 13 14 15


(1,5) 0
(1.5) 0
(5,9) =1   (9,13)=1





"""

def min_hand_moves(notes, k):
    if len(notes)==0:
        return 0
    min_moves=0
    low=notes[0]
    high=notes[0]

    for i in range(1, len(notes)):
        low=min(notes[i], low)
        high=max(high, notes[i])

        if high-low > k:
            low=notes[i]
            high=notes[i]
            min_moves+=1
    return min_moves

def hand_groups(notes: list[int], k: int) -> list[list[int]]:
    if len(notes)==0:
        return []
    min_moves = 0

    low = notes[0]
    high = notes[0]
    result=[]
    keys=[notes[0]]
    for i in range(1, len(notes)):
        low = min(notes[i], low)
        high = max(high, notes[i])

        if high - low > k:
            result.append(keys)
            low = notes[i]
            high = notes[i]
            min_moves += 1
            keys=[notes[i]]
        else:
            keys.append(notes[i])

    result.append(keys)
    return result

print(min_hand_moves([5, 3, 8, 1], 4))
# 2
print(hand_groups([5, 3, 8, 1], 4))
# [[5, 3], [8], [1]]
print(min_hand_moves([1, 3, 5, 7, 9, 11], 4))
# 1
print(hand_groups([1, 3, 5, 7, 9, 11], 4))
#[[1, 3, 5], [7, 9, 11]])
print(min_hand_moves([5,9,1], 4))
# 1
print(hand_groups([5,9,1], 4))
[[5, 6, 7, 8, 9], [1]]
print(min_hand_moves([10,1,10,1], 4))
# 3
print(hand_groups([10,1,10,1], 4))
[[1], [10], [1]]
print(min_hand_moves([3,1,2,1], 4))
# 0
print(min_hand_moves([1,10,15,2], 4))
# 3
print(min_hand_moves([1, 2, 3, 4, 5], 4))
# 0
print(min_hand_moves([1], 4))
# 0
print(min_hand_moves([1,10,15], 4))
# 2
print(min_hand_moves([1,10,15,2],4))
# 3
print(hand_groups([1,10,15,2],4))
# [[1], [10], [15], [2]]







