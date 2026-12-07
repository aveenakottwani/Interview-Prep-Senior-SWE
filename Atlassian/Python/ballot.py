from collections import defaultdict

def count_votes(ballots):
    points = defaultdict(int)
    for ballot in ballots:
        seen = set()
        for j, c in enumerate(ballot[:3]):
            if c in seen:
                continue                   # repeat on one ballot: position used, no points
            seen.add(c)
            points[c] += 3 - j             # 3, 2, 1
    return sorted(points, key=lambda c: (-points[c], c))



def count_votes_strategy1(ballots):
    points = defaultdict(int)
    last = {}                              # ballot index where the total last changed
    for i, ballot in enumerate(ballots):
        seen = set()
        for j, c in enumerate(ballot[:3]):
            if c in seen:
                continue
            seen.add(c)
            points[c] += 3 - j
            last[c] = i
    # tie: whoever reached the total first (smaller last index) wins
    return sorted(points, key=lambda c: (-points[c], last[c], c))



def count_votes_strategy2(ballots):
    points = defaultdict(int)
    places = defaultdict(lambda: [0, 0, 0])   # times in 1st, 2nd, 3rd place
    for ballot in ballots:
        seen = set()
        for j, c in enumerate(ballot[:3]):
            if c in seen:
                continue
            seen.add(c)
            points[c] += 3 - j
            places[c][j] += 1
    # tie: more 1st-place votes, then 2nd, then 3rd
    return sorted(points, key=lambda c: (-points[c], -places[c][0], -places[c][1], -places[c][2], c))