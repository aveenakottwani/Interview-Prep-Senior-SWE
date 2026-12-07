from collections import defaultdict


def song_chain(songs, start_song):
    def dfs(current_song, song_chain):
        nonlocal result, maxLen, map_
        last_word=current_song.split(" ")[-1]

        if last_word not in map_ or len(map_[last_word])==0:
            if maxLen < len(song_chain):
                maxLen = len(song_chain)
                result=list(song_chain)
        else:
            for song in map_[last_word]:
                map_[last_word].remove(song)
                song_chain.append(song)
                dfs(song, song_chain)
                song_chain.pop()
                map_[last_word].add(song)




    map_=defaultdict(set)
    for song in songs:
        start_word=song.split(" ")[0]
        map_[start_word].add(song)

    maxLen=0
    result=[]

    dfs(start_song, [start_song])

    return result





