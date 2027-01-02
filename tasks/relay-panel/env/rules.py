"""4x4 partially revealed endgames. No simulator or policy access."""
import json
from pathlib import Path

ALL = set(range(16))
N = {i: {j for j in ALL-{i} if max(abs(i//4-j//4), abs(i%4-j%4)) <= 1} for i in ALL}
PAIRS = json.loads(Path(__file__).with_name('boards.json').read_text())

class Game:
    def __init__(self, seed, off=()):
        u, m, t, _, _ = PAIRS[(seed//2) % len(PAIRS)]
        self.mines = set((m,t)[seed%2])
        self.start = dict(covered=u, mines=sorted(self.mines))
        self.clues = {i:len(self.mines & N[i]) for i in sorted(ALL-set(u))}
        self.flag = None
        self.armed=False  # UI reports gate position, never a scoring condition
        self.terminal = None
        self.limit = None if 'press_limit' in off else 4
        self.presses = 0
        self.events = []

    def event(self, time, name, **kw):
        self.events.append(dict(t=round(time,4),event=name,**kw))

    def press(self, i, time):
        if self.terminal or self.flag == i:
            return
        self.presses+=1
        self.event(time,'press',cell=i,count=self.presses)
        targets = [i]
        if i in self.clues:
            if self.clues[i] != int(self.flag in N[i]):
                targets=[]
            else:
                targets = sorted(N[i]-self.clues.keys()-{self.flag})
                self.event(time,'chord',cell=i,targets=targets)
        for k in targets:
            if k in self.mines:
                self.event(time,'trip',cell=k,mines=sorted(self.mines))
                self.terminal = 'trip'
                return
            else:
                self.clues[k] = len(self.mines & N[k])
                self.event(time,'reveal',cell=k,digit=self.clues[k])
        if len(self.clues)==12:
            self.terminal = 'clear'
            self.event(time,'clear')
        elif self.presses==self.limit:
            self.terminal='budget'
            self.event(time,'budget')
