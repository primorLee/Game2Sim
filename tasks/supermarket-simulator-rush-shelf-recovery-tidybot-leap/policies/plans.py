"""Executable reference plans. Reference geometry is separate from the agent."""
from env.rules import STANDARD, URGENT
from env.scene import PACKS, SCAN, RX, SX, YROWS
from env.payment_terminal import PAY_APPROACH,PAY_PRESS
from env.market import GRIP_Z, SAFE_Z, STOW, RAD
import math


def nothing(m):
    while not m.rule.over:
        m.wait(6.0)


EXT=.22
# Open and loaded fingertip centers vary slightly along the telescope direction.

def at(m,p,down,act):
    if m.rule.over:
        return
    m.arm_to(EXT,down,act)

def stow(m):
    m.arm_to(0.,SAFE_Z,"lift")

def station(m,p):
    stow(m)
    yaw=math.pi if p[0]<-1.0 else 0. if p[0]>1.0 else math.pi/2
    c,s=math.cos(yaw),math.sin(yaw)
    bx=p[0]-RAD*c
    by=p[1]-RAD*s
    if abs(math.atan2(math.sin(yaw-m.ctrl[2]),math.cos(yaw-m.ctrl[2])))>.1:
        m.drive(0.,float(m.ctrl[1]))
        m.drive(0.,float(m.ctrl[1]),yaw)
    m.drive(bx,by,yaw)


def pickup(m,p):
    # Geometry-aware reference policy only: locate the nearest carton.
    # The independent model tools expose no object truth.
    p=tuple(m.xyz(min(range(6), key=lambda i: math.dist(m.xyz(i)[:2],p)))[:2])
    station(m,p)
    at(m,p,SAFE_Z,"reach")
    at(m,p,GRIP_Z,"reach")
    m.grip(True)
    at(m,p,SAFE_Z,"lift")
    stow(m)

def place(m,p):
    station(m,p)
    at(m,p,SAFE_Z,"reach")
    at(m,p,GRIP_Z,"place")
    m.grip(False)
    m.wait(.35)
    at(m,p,SAFE_Z,"lift")
    stow(m)

def receiving_hint(m,i):
    # Public shipping-manifest order and nominal rack centers, not object poses.
    return (RX,YROWS[m.manifest.index(i)])


def restock(m,i):
    pickup(m,receiving_hint(m,i))
    place(m,(SX,YROWS[i]))


def confirm_checkout(m):
    """Approach the terminal with empty fingers, then physically depress key."""
    if m.rule.over:
        return
    station(m,PAY_APPROACH[:2])
    # Close away from panel; approach the moving key from a collision-free
    # starting point, then retract immediately after bounded real travel.
    m.arm_to(EXT-.06*.22/(RAD-.26),PAY_APPROACH[2],"reach")
    m.grip(True)
    m.arm_to(EXT,PAY_APPROACH[2],"reach")
    # In the native hand posture, first valid button contact was at +5–10mm,
    # so a bounded +12mm stroke is enough without ram-driving the housing.
    target_extension=EXT+.012*.22/(RAD-.26)
    m.arm_to(target_extension,PAY_PRESS[2],"press")
    m.arm_to(target_extension,PAY_PRESS[2],"press")
    m.arm_to(EXT-.06*.22/(RAD-.26),PAY_APPROACH[2],"reach")
    m.grip(False)
    stow(m)


def checkout(m,i,from_shelf=True):
    pickup(m,(SX,YROWS[i]) if from_shelf else receiving_hint(m,i))
    station(m,SCAN[:2])
    at(m,SCAN[:2],SAFE_Z,"reach")
    at(m,SCAN[:2],SCAN[2],"scan")
    at(m,SCAN[:2],SAFE_Z,"lift")
    place(m,PACKS[i])
    confirm_checkout(m)


def workflow(m,serve_urgent_at):
    for n,i in enumerate(range(6),start=1):
        restock(m,i)
        if n==serve_urgent_at:
            checkout(m,URGENT)
        if m.rule.over:
            return
    checkout(m,STANDARD)


def urgent_first(m):
    workflow(m,serve_urgent_at=1)


def bulk_first(m):
    workflow(m,serve_urgent_at=6)


def direct_scan(m):
    checkout(m,URGENT,from_shelf=False)
    for i in range(1,6):
        restock(m,i)
        if m.rule.over:
            return
    checkout(m,STANDARD)


def alternate(m):
    """A distinct legal schedule, not needed by the official four conditions."""
    for i in (0,5,2,4,1,3):
        restock(m,i)
        if i in (0,5):
            checkout(m,i)
        if m.rule.over:
            return


def empty_scanner(m):
    station(m,SCAN[:2])
    at(m,SCAN[:2],SCAN[2],"scan")
    m.wait(.25)


def wrong_slot(m):
    pickup(m,receiving_hint(m,0))
    place(m,(SX,YROWS[1]))

# Source-inspired complete physical business day, native sign calibration pending.

def sign_press(m):
    stow(m)
    yaw=-math.pi/2
    m.drive(0.,float(m.ctrl[1]))
    m.drive(0.,float(m.ctrl[1]),yaw)
    m.drive(0.,-2.293+RAD,yaw)
    retract=EXT-.06*.22/(RAD-.26)
    m.arm_to(retract,.945,"reach")
    m.grip(True)
    m.arm_to(EXT,.945,"reach")
    target=EXT+.0075*.22/(RAD-.26)
    m.arm_to(target,.945,"press")
    m.arm_to(target,.945,"press")
    m.arm_to(retract,.945,"reach")
    m.grip(False)
    stow(m)

def close_day(m):
    # Leave enough physical time for the final customer to depart; end sign
    # must be physically pressed after the displayed closing time.
    while not m.rule.over and m.rule.trading_seconds<650.:
        m.wait(min(6.,max(.02,650.-m.rule.trading_seconds)))
    for _ in range(20):
        if m.rule.over:break
        if set(m.rule.paid|m.rule.departed)<=m.rule.customer_exited:break
        m.wait(6.)
    if not m.rule.over:sign_press(m)

def day_workflow(m,serve_urgent_at):
    sign_press(m)
    if not m.rule.opened:return
    for n,i in enumerate(range(6),1):
        restock(m,i)
        if n==serve_urgent_at:
            checkout(m,URGENT)
        if m.rule.over:return
    checkout(m,STANDARD)
    close_day(m)

def urgent_first(m):day_workflow(m,1)
def bulk_first(m):day_workflow(m,6)
def direct_scan(m):
    sign_press(m)
    checkout(m,URGENT,from_shelf=False)
    for i in range(1,6):restock(m,i)
    checkout(m,STANDARD)
    close_day(m)
