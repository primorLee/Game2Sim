"""Consecutive measured support or button-contact detector."""
class Stable:
    def __init__(self,n=4):self.n=n;self.count={};self.fired=set()
    def update(self,keys):
        keys=set(keys);self.count={k:self.count.get(k,0)+1 for k in keys}
        self.fired.intersection_update(keys)
        for k in sorted(keys):
            if self.count[k]>=self.n and k not in self.fired:
                self.fired.add(k);yield k
