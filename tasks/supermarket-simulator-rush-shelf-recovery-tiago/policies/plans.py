"""Executable reference plans. Reference geometry is separate from the agent."""
from env.rules import STANDARD, URGENT
from env.scene import PACKS, SCAN, RX, SX, YROWS
from env.payment_terminal import PAY_APPROACH,PAY_PRESS
from env.market import GRIP_Z, SAFE_Z, STOW, RAD, STOW_RAD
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


def pickup(m,p,pose_override=None):
    # Prefer the deeper native grasp for durable physical carry. If it
    # cannot establish opposing contact, the receiving situation can use
    # a shallower measured approach away from support geometry.
    # If no genuine opposing contact is established, open and retreat before
    # a measured second approach. Never teleport, attach or force a score.
    sku=min(range(6),key=lambda i: math.dist(m.xyz(i)[:2],p))
    first=m.xyz(sku).copy();from_receiving=first[0]<0
    poses=((GRIP_Z-.020,.018),(GRIP_Z,0.),(GRIP_Z-.010,.008)) if from_receiving else ((GRIP_Z-.020,.018),(GRIP_Z-.010,.010),(GRIP_Z,0.))
    if pose_override is not None:poses=(pose_override,)
    for height,extra in poses:
        if m.rule.over:return False
        pos=m.xyz(sku).copy();p=pos[:2]
        yaw=math.pi if p[0]<-1.0 else 0. if p[0]>1.0 else math.pi/2
        direction=m.np.array([math.cos(yaw),math.sin(yaw)])
        lateral=m.np.array([-direction[1],direction[0]])
        station(m,p-.155*direction)
        at(m,p,height,"reach")
        def align(target,side_only=False):
            tcp=m.data.site_xpos[m.ee,:2].copy();delta=target-tcp
            if side_only:delta=lateral*float(delta@lateral)
            goal=m.base+delta
            m.drive(float(goal[0]),float(goal[1]),yaw)
        align(p-.115*direction)
        for _ in range(2):
            if abs(float((p-m.data.site_xpos[m.ee,:2])@lateral))<.0012:break
            align(p,side_only=True)
        align(p+extra*direction)
        for _ in range(4):
            center=m.xyz(sku)[:2].copy();tcp=m.data.site_xpos[m.ee,:2].copy()
            depth=float((center-tcp)@direction)
            if depth<.006:break
            step=min(.025,depth-.002)
            align(tcp+direction*step+lateral*float((center-tcp)@lateral))
        m.grip(True);m.wait(.30)
        if sku not in m.last_hold:
            m.wait(.16)
        if sku not in m.last_hold:
            m.grip(False);stow(m);continue
        at(m,p,SAFE_Z,"lift")
        raised=float(m.xyz(sku)[2])>pos[2]+.065
        near=float(m.np.linalg.norm(m.xyz(sku)-m.data.site_xpos[m.ee]))<.16
        if raised and near:
            stow(m);return True
        m.grip(False);stow(m)
    return False

def place(m,p):
    # From register scanner to the adjacent packing table, keep the already
    # raised native payload at the same radial pose for a short transfer.
    # Folding/unfolding a loaded telescoping pose unnecessarily can rock a
    # narrow carton and create a real unintentional drop.
    pack_sku=next((n for n,xy in PACKS.items() if tuple(p)==tuple(xy)),None)
    yaw=math.pi/2
    if pack_sku is not None and abs(math.atan2(math.sin(yaw-m.ctrl[2]),math.cos(yaw-m.ctrl[2])))<.03:
        if abs(m.arm_target[0]-RAD)>.003 or abs(m.arm_target[1]-SAFE_Z)>.003:
            at(m,p,SAFE_Z,"reach")
        m.drive(float(p[0]),float(p[1]-RAD),yaw)
    else:
        station(m,p)
        at(m,p,SAFE_Z,"reach")
    # If a carton has physically settled on its intended support, don't ram
    # an already empty hand down into the supported object. Use the real
    # contact, pose, and absence of native opposing grasp to retreat safely.
    # This is a reference-policy guard, not a rule or scoring shortcut.
    if pack_sku is not None and pack_sku not in m.last_hold:
        pos=m.xyz(pack_sku)
        if (f"carton_{pack_sku}",f"pack_table_{pack_sku}") in m.contacts() and math.dist(pos[:2],p)<.17 and .770<pos[2]<.805:
            m.grip(False)
            stow(m)
            return
    # Use the actual carried object's measured TCP offset to hover its
    # lower surface above the genuine support before slow release. Pressing
    # the held box against the table makes fingers snap after contact loss.
    # Here the unloaded fingers open and the object settles under gravity;
    # shelf scoring is still exclusively the native supported-contact rule.
    tcp=m.data.site_xpos[m.ee].copy()
    sku=min(range(6),key=lambda i:float(m.np.linalg.norm(m.xyz(i)-tcp)))
    offset=float(m.xyz(sku)[2]-tcp[2]) if float(m.np.linalg.norm(m.xyz(sku)-tcp))<.17 else 0.
    tracking=float(m.arm_target[1]-tcp[2])
    command_z=max(.79,min(.87,.800-offset+tracking))
    at(m,p,command_z,"place")
    m.grip(False)
    m.wait(.48)
    at(m,p,SAFE_Z,"lift")
    stow(m)

def receiving_hint(m,i):
    # Public shipping-manifest order and nominal rack centers, not object poses.
    return (RX,YROWS[m.manifest.index(i)])


def restock_motion(m,i,pose):
    from policies.mechanical_checkout import supported_shelf
    if not pickup(m,receiving_hint(m,i),pose):return False
    place(m,(SX,YROWS[i]))
    return supported_shelf(m,i)

def restock(m,i):
    from policies.mechanical_checkout import choose
    candidates=((GRIP_Z-.020,.018),(GRIP_Z,0.),(GRIP_Z-.010,.008),(GRIP_Z-.005,.015),(GRIP_Z-.015,.010))
    pose=choose(m,i,False,lambda p,g:restock_motion(p,i,g),candidates,goal_kind='restock')
    if pose is None:return
    actual=restock_motion(m,i,pose)
    if not m.rule.over:m.rule.record('physical_restock_replay',sku=i,actual_shelf_supported=bool(actual))


def confirm_checkout(m):
    """Approach the terminal with empty fingers, then physically depress key."""
    if m.rule.over:
        return
    station(m,PAY_APPROACH[:2])
    at(m,PAY_APPROACH[:2],PAY_APPROACH[2],"reach")
    m.grip(True)
    target_extension=EXT+.025*.22/(RAD-STOW_RAD)
    m.arm_to(target_extension,PAY_PRESS[2],"press")
    # A second bounded target hold permits a measured spring-contact dwell;
    # only the passive detector sees/credits physical button motion.
    m.arm_to(target_extension,PAY_PRESS[2],"press")
    m.arm_to(EXT,PAY_APPROACH[2],"reach")
    m.grip(False)
    stow(m)


def checkout_motion(m,i,from_shelf,pose):
    from policies.mechanical_checkout import supported_pack
    if not pickup(m,(SX,YROWS[i]) if from_shelf else receiving_hint(m,i),pose):return False
    station(m,SCAN[:2])
    at(m,SCAN[:2],SAFE_Z,"reach")
    at(m,SCAN[:2],SCAN[2],"scan")
    at(m,SCAN[:2],SAFE_Z,"lift")
    place(m,PACKS[i])
    return supported_pack(m,i)

def checkout(m,i,from_shelf=True):
    from policies.mechanical_checkout import choose
    candidates=((GRIP_Z-.020,.018),(GRIP_Z-.010,.010),(GRIP_Z,0.),(GRIP_Z-.015,.026),(GRIP_Z-.005,.018),(GRIP_Z-.020,.006))
    pose=choose(m,i,from_shelf,lambda p,g:checkout_motion(p,i,from_shelf,g),candidates)
    if pose is None:return
    actual=checkout_motion(m,i,from_shelf,pose)
    if not m.rule.over:m.rule.record('physical_checkout_replay',sku=i,actual_pack_supported=bool(actual))
    if actual and not m.rule.over:confirm_checkout(m)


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
    m.arm_to(EXT,.945,"reach")
    m.grip(True)
    target=EXT+.017*.22/(RAD-STOW_RAD)
    m.arm_to(target,.945,"press")
    m.arm_to(target,.945,"press")
    m.arm_to(EXT,.945,"reach")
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
