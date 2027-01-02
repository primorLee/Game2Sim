"""Small contact-based progress accumulators; no command names in the event logic."""
class Dwell:
    def __init__(self,n=12): self.count={};self.n=n;self.done=set()
    def update(self,keys):
        keys=set(keys);self.count={k:self.count.get(k,0)+1 for k in keys}
        out={k for k,v in self.count.items() if v>=self.n and k not in self.done}
        self.done.update(out);return out
class Stroke:
    def __init__(self):self.coverage={};self.cells={}
    def touch(self,patch,color,x,center):
        # Three physical tool-center positions must receive measured contact.
        b=min(2,max(0,int((x-center+.045)/.03)))
        key=(patch,color);self.coverage.setdefault(key,set()).add(b)
        cells=self.cells.setdefault(patch,{})
        cells[b]=color
        return len(cells)==3 and all(v==color for v in cells.values())
