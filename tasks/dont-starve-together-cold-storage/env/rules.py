"""Public inventory, layout and storage clock. All quantities are SI unless marked."""
from math import hypot, isfinite
from random import Random

DAY = 480.0
HORIZON = 4.0
DT = .002
WATCHDOG = 75.0
TRAVEL, TOP = .012, .057
PRESS = (.624, .052)
HEIGHT = .038
HALF = .024
FRESH_DAYS = dict(berries=6, meat=6, monster=6, carrot=10, pumpkin=10)
FOOD = tuple(FRESH_DAYS)
SLOTS = ((.368,-.025),(.368,.090),(.502,-.083),(.502,.032),(.502,.147))
BOARD = tuple((.312+.070*i,-.238) for i in range(5))
RATES = dict(rack=1., ice=.5, salt=.25)
TASK = "Store all five raw portions. Keep all five from turning to Rot by day 4. Press to depart."


def layout(seed, twin=False):
    # The same physical arrangement can carry two different freshness panels.
    rng = Random(int(seed))
    names=list(FOOD)
    rng.shuffle(names)
    positions={n:(round(x+rng.uniform(-.004,.004),6),round(y+rng.uniform(-.008,.008),6),.034)
               for n,(x,y) in zip(names,BOARD)}
    fast=list(FOOD[:3])
    slow=list(FOOD[3:])
    rng.shuffle(fast)
    rng.shuffle(slow)
    if twin:
        fast.reverse()
        slow.reverse()
    # Two perishables need salt. One longer-lived portion looks more depleted
    # than the urgent 6-day portion. No gap depends on a single physics step.
    pct={fast[0]:rng.randint(26,30),slow[0]:rng.randint(22,24),
         fast[2]:rng.randint(76,92)}
    if seed % 2:
        pct[fast[1]]=rng.randint(39,57)
        pct[slow[1]]=rng.randint(13,17)
    else:
        pct[fast[1]]=rng.randint(26,31)
        pct[slow[1]]=rng.randint(43,72)
    return dict(positions=positions, percent={n:pct[n] for n in names})


def zone(p):
    if len(p)!=3 or not all(map(isfinite,p)) or abs(p[2]-HEIGHT-HALF)>.005:
        return None
    return next((i for i,(x,y) in enumerate(SLOTS) if hypot(p[0]-x,p[1]-y)<=.022),None)


def store(slot):
    return 'rack' if slot is None else ('salt' if slot<2 else 'ice')


def stable(vel, upright, support, held):
    return (support and not held and upright>.985 and hypot(*vel[:3])<.012
            and hypot(*vel[3:])<.18)


def conclude(percent, slots, elapsed, off=()):
    """The trip starts after a valid, released departure press.

    The open packing station counts as normal inventory during loading. Only
    the sealed containers apply their preservation rates on the trip.
    """
    if set(percent)!=set(FOOD) or set(slots)!=set(FOOD):
        raise ValueError('Missing or extra item')
    if not 0<=elapsed<WATCHDOG or not set(off)<={'ice_penalty','full_load'}:
        raise ValueError('Invalid time or ablation')
    placed = [s for s in slots.values() if s is not None]
    if len(set(placed))!=len(placed) or not set(placed)<=set(range(5)):
        return 'invalid_storage', {}
    if len(placed)!=len(FOOD) and 'full_load' not in off:
        return 'incomplete_storage', {}
    remaining={}
    for name in FOOD:
        location=store(slots[name])
        rate=RATES['salt'] if location=='ice' and 'ice_penalty' in off else RATES[location]
        remaining[name]=round(FRESH_DAYS[name]*percent[name]/100 - elapsed/DAY -
                              rate*(HORIZON-elapsed/DAY),7)
    return ('preserved' if min(remaining.values())>0 else 'rotted'),remaining
