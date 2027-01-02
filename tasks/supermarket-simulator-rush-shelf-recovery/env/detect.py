"""Convert MuJoCo contacts and pose occupancy into discrete market events."""
from env.scene import SCAN


def shelf_contact(sku, pose, slots, contacts, speed, both_fingers):
    """Return a supported slot after release, not simply a position match."""
    x,y,z=pose
    if both_fingers or speed > .12 or not (.770 < z < .829):
        return None
    for slot,(sx,sy) in slots.items():
        if abs(x-sx)<.090 and abs(y-sy)<.100 and (f"carton_{sku}",f"shelf_top_{slot}") in contacts:
            return slot
    return None


def in_scan_zone(pose, both_fingers):
    return both_fingers and all(abs(q-ref) < width for q,ref,width in zip(pose,SCAN,(.105,.085,.11)))
