import bisect


class SnapshottableMap:
    def __init__(self):
        self.map = {}
        self.current_snap_id=1
        self.snapshot_key_map={}

    def binary_search(self, values, low, high, target):

        while low <= high:
            mid = (low+high)//2
            if values[mid][0] == target:
                return mid
            elif target < values[mid][0]:
                high=mid-1
            else:
                low=mid+1
        return low-1 # if target is not found


    def get(self,key:int, snap_id:int=None)-> int:
        if key not in self.snapshot_key_map:
            raise KeyError

        if snap_id is None:
            return self.map[key]

        if snap_id > self.current_snap_id:
            raise ValueError

        values_list=self.snapshot_key_map.get(key)
        index_insort=bisect.bisect_right([snapshot_id for snapshot_id, _ in  values_list],snap_id)

        return self.snapshot_key_map[key][index_insort-1][1]


    def snapshot(self)-> int:
        self.current_snap_id+=1
        return self.current_snap_id-1

    def put(self,key:int, value:int)-> int:
        if key in self.snapshot_key_map:
            # Update the existing value
            value_list=self.snapshot_key_map[key]
            if len(value_list) > 0:
                last_snap_id, last_value=value_list[-1]
                if last_snap_id == self.current_snap_id:
                    value_list.pop() # delete the last (snap,value)
        else:
            self.snapshot_key_map[key]=[]
        # add a new entry
        self.snapshot_key_map[key].append((self.current_snap_id, value))
        self.map[key]=(value)
        return

    def delete(self, key:int)-> None:

        if key not in self.map:
            return

        del self.map[key]

        if key in self.snapshot_key_map:
            ## remove last value for current snapshot (update in this snapshot)
            values_list=self.snapshot_key_map[key]
            if len(values_list) > 0:
                last_snap_id, last_value=values_list[-1]
                if last_snap_id == self.current_snap_id:
                    values_list.pop()
            if len(values_list) == 0:
                del self.snapshot_key_map[key]
        return



