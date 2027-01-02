"""Reference scripts use the panel readout only. They never see the seed."""
from itertools import combinations
from env.rules import ALL, N

def consistent(clues):
    return [set(p) for p in combinations(sorted(ALL-clues.keys()),4)
            if all(len(N[i].intersection(p))==n for i,n in clues.items())]

def opening(clues):
    a,b = consistent(clues)
    for i in sorted(clues):
        unknown = N[i]-clues.keys()
        common = unknown & a & b
        probe = unknown-a-b
        if clues[i]==1 and len(unknown)==3 and len(common)==1 and len(probe)==2:
            if any(len(N[k]&a)!=len(N[k]&b) for k in probe):
                return min(common),i,a^b
    raise ValueError('No informative chord')

def solve(read, reverse=False, chord=True, mark=True):
    start=read()['clues']
    flag, key, pair = opening(start)
    if mark:
        yield 'push',0
        yield 'turn',0
        yield 'mark',flag
    if chord:
        yield 'press',key
    else:
        for k in sorted(N[key]-start.keys()-{flag}):
            yield 'press',k
    clues = read()['clues']
    possible = consistent(clues)
    if len(possible)!=1:
        return
    mines, = possible
    # Both alternatives use the same motors. Only the first choice differs.
    choice = min(pair & mines if reverse else pair-mines)
    yield 'press',choice
    for i in sorted(ALL-read()['clues'].keys()-mines):
        yield 'press',i

def update(read):
    yield from solve(read)

def invert(read):
    yield from solve(read,reverse=True)

def singles(read):
    yield from solve(read,chord=False)

def direct(read):
    yield from solve(read,chord=False,mark=False)

def frozen(read):
    clues = read()['clues']
    flag, key, pair = opening(clues)
    a,b = consistent(clues)
    opened = N[key]-clues.keys()-{flag}
    yield 'push',0
    yield 'turn',0
    yield 'mark',flag
    yield 'press',key
    yield 'press',min(pair)
    for i in sorted(ALL-clues.keys()-a-b-opened):
        yield 'press',i

def sweep(read):
    for i in sorted(ALL-read()['clues'].keys()):
        yield 'press',i

def nothing(read):
    return iter(())

