
from typing import Optional

from dataclasses import dataclass


@dataclass
class Node:
    def __init__(self, key :int =None, value :int =None, _next :Optional["Node" ] =None, _prev :Optional["Node" ] =None):
        self.key = key if key is not None else None
        self.value = value if value is not None else None
        self._next = _next if _next is not None else None
        self._prev = _prev if _prev is not None else None

class LinkedList: # Nodehead->Nodetail
    def __init__(self):
        self.head =Node()
        self.tail =Node()
        self.head._next =self.tail
        self.tail._prev =self.head

    def add_to_start(self, node )->None: # Nodehead -> Node(4,4) ->Nodetail, # Nodehead  ->Node(5,5) -> Node(4,4)->Nodetail, # Nodehead -> Node(4,4) ->Node(5,5)->Nodetail, # Nodehead ->Node(7,7)-> Node(4,4) ->Node(5,5)->Nodetail
        head_next =self.head._next # Node5

        self.head._next =node # head-> node4
        node._prev =self.head # head <- node4

        node._next =head_next # node4-> node5
        head_next._prev =node # node4 <- node5

    def remove_from_end(self )->Node  :# Nodehead ->Node(7,7)-> Node(4,4) ->Node(5,5)->Nodetail
        tail_prev =self.tail._prev # Node5

        self.remove_node(tail_prev) # Node 5
        return tail_prev

    def remove_node(self, node)  :# Nodehead  ->Node(5,5) -> Node(4,4)->Nodetail , node=(4,4)# # Nodehead ->Node(7,7)-> Node(4,4) ->Node(5,5)->Nodetail , node5
        node_prev =node._prev # Node 5
        node_next =node._next # tail

        node_prev._next =node_next # Node5-> tail
        node_next._prev =node_prev # Node5 <- tail
        return # # Nodehead  ->Node(5,5)->Nodetail , node=(4,4)



class LRUCache:
    def __init__(self, capacity):
        self.capacity =capacity
        self.root =LinkedList() # Nodehead -> Node(4,4) ->Nodetail, # Nodehead -> Node(5,5) -> Node(4,4)->Nodetail, # Nodehead -> Node(4,4) ->Node(5,5)->Nodetail, # Nodehead ->Node(7,7)-> Node(4,4) ->Node(5,5)->Nodetail
        self.key_node_map ={} # 4-> Node(4,4) 5-> Node(4,4)

    def get(self, key):
        if key not in self.key_node_map:
            return -1

        node = self.key_node_map[key]
        self.root.remove_node(node)
        self.root.add_to_start(node)
        return node.value

    def put(self, key, value): # c.put(4,4), c.put(5,5), c.put(4,6), c.put(7,7)
        if key not in self.key_node_map:
            node =Node() # c.put(4,4), c.put(5,5) Empty node, c.put(7,7)
        else:
            # get node c.put(4,6)
            node =self.key_node_map[key] # node(4,4) <- 4
            # remove node
            self.root.remove_node(node) # remove -> # Nodehead -> Node(5,5) ->Nodetail

        node.key =key
        node.value =value # Node(4, 4-> 6) # New Node(7,7)
        self.root.add_to_start(node) # add afterHead c.put(4,4),  add afterHead c.put(5,5) # add /replace (4,6) # add afterHead c.put(7,7)
        self.key_node_map[key] =node # map

        if len(self.key_node_map) > self.capacity: # 1 > 2, 2>2 No , 2>2, 3>2 Yes
            removed_node =self.root.remove_from_end() # Node5
            del self.key_node_map[removed_node.key] # 5->Node(5,5 delete)
        return # Nodehead ->Node(7,7)-> Node(4,4)->Nodetail

c = LRUCache(2)
c.put(4 ,4);
c.put(5, 5)
print(c.get(4)) # -> 4
# 4
c.put(4, 6)   # replaces 4,4-> 4,6
c.put(7 ,7)      # evicts key 5
print(c.get(5)) # -> -1
# -1
print(c.get(4)) # -> 6
# 6
print(c.get(7)) # -> 7
# 7