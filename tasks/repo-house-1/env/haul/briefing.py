"""What a model is told before a game starts."""

from __future__ import annotations

from haul.cart import BAR, LENGTH, WIDTH
from haul.game import LONGEST_S
from haul.house import PLATFORM, ROOM, House, pits
from haul.places import doorway, narrow, tells
from haul.rules import COUNTDOWN_S, SETTLE_S
from haul.tools import EMBODIED, MOTIONS, PICTURE_SIZE, SKILLS

KEEP_OFF = 0.30  # metres, a little more than the base is wide to each side
CART_BEFORE = 0.20  # metres. Then all of the cart is on the platform, and the robot at its bar is not


def briefing(house: House, tier: str, paused: bool, max_calls: int) -> str:
    several = len(house.exits) > 1
    lines = [
        "You are a robot with one arm on wheels. Bring valuables out of a house, and do not damage "
        "them.",
        "",
        "HOW A GAME GOES",
        f"The house holds valuables worth ${sum(v.worth for v in house.valuables):,}. Most of them "
        "stand on furniture, some on the floor, and any room can have some. You start in your truck, with a cart in front of you."
        + (f" There are {len(house.exits)} extraction rooms, to be done one after another." if several else ""),
        "1. Collect valuables. They are safest in the cart: nothing there can be damaged.",
        "2. Find " + ("an" if several else "the") + f" extraction room. It has a platform in its middle, {2 * PLATFORM:g} m wide and with a "
        "striped edge, and a button on a post beside it. The button sets the platform to work.",
        f"3. Valuables worth ${house.quota:,} have to be on the platform, in the cart or beside it. "
        f"When they have been there for {SETTLE_S:g} s, a press comes down after {COUNTDOWN_S:g} s "
        "more and takes everything on the platform, except for the cart. What lies across the edge is "
        "crushed.",
        f"The press ends the game if it hits you, so keep the middle of the base {KEEP_OFF * 100:.0f} cm away from "
        "the edge of the platform by then, also where you press the button from. At the bar of a "
        "cart that stands in the middle of the platform you are too close. Bring enough valuables first and press the button last, or "
        f"leave the cart {CART_BEFORE * 100:.0f} cm before the middle."
        + (f" The same is wanted on each of the {len(house.exits)} platforms. Only one can be at work at a time, and what is taken beyond the goal does not count for the next." if several else ""),
        "4. " + ("When all platforms are done, d" if several else "D") + "rive back into the truck and press the button there. That wins the game.",
        "",
        "WHAT DAMAGE COSTS",
        "A knock or a fall takes away some of a thing's value, the harder the more. Most things lose "
        "a tenth when they fall off a table. Glass and china break when they fall by more than a "
        "few centimetres, or when they are carried against something. What has lost most of its "
        "value is gone.",
        "",
        "THE HOUSE",
        f"All rooms are squares of {ROOM:g} by {ROOM:g} m. Doorways are {doorway():g} m wide and in the "
        f"middle of a side. The way between a doorway and the middle of its room is {'free in most rooms' if narrow() else 'always free'}. "
        "Places are given as [x, y] in metres on a map; 0 degrees is along x, and 90 degrees along "
        "y. The map grows with the rooms that you have been in. It shows neither furniture nor "
        "valuables.",
        *_special(house),
        "",
        "THE ROBOT",
        "The base is round, 50 cm wide, and drives in all directions. The hand has two fingers that "
        "point down and open 8 cm wide. It holds things by friction alone. The arm reaches places "
        "between 30 and 75 cm from the middle of the base, best straight ahead at 55 cm. On the floor "
        "it is only 42 to 60 cm, and 1.15 m above it no more than 58 cm. It reaches nothing that is "
        "more than 60 degrees to the left of straight ahead.",
        f"The cart is {LENGTH * 100:.0f} cm long and {WIDTH * 100:.0f} cm wide inside. Its handle is a short bar "
        f"{BAR[2] * 100:.0f} cm above the floor and {-BAR[0] * 100:.0f} cm behind its middle, between two "
        "dark plates with a yellow stripe along each. To take it, stand 46 cm behind the bar and look "
        "where the cart looks. With the hand on the bar the robot pushes the cart.",
        "",
        *_tier(tier),
        "",
        "TIME AND CALLS",
        "The house stands still while you think. Only actions take time."
        if paused
        else "The house does not wait while you think. Thinking takes time, too.",
        f"You have {max_calls} calls and {LONGEST_S * len(house.exits) / 60:g} minutes in the house.",
    ]
    return "\n".join(lines)


def _special(house: House) -> list[str]:
    """What is special about this level."""
    lines = []
    if any(room.open for room in house.rooms.values()):
        lines.append("Some squares that lie next to each other have no wall between them. The map tells these open sides, too.")
    if pits(house):
        lines.append(
            "There are holes in the floor. The map does not show them. `drive` and `go_to` go around them, `step` and `push` "
            "do not. What falls into one is lost, and when the middle of the robot gets over one the game is over."
        )
    if tells():
        lines += [
            "",
            "WHAT IS SPECIAL HERE",
            *tells(),
            "The robot begins with 100 points of health, which the display shows. Without any left the game is lost.",
        ]
    return lines


def _tier(tier: str) -> list[str]:
    wide, high = PICTURE_SIZE
    pictures = (
        f"Every answer brings two pictures, {wide} pixels wide and {high} high: `head` looks from a "
        "mast at what is in front of the robot, and `wrist` looks down from the hand, past the "
        "fingertips."
    )
    if tier == SKILLS:
        return ["YOUR TOOLS", "Each tool is a whole skill, and the answers list what is where. " + pictures]
    lines = [
        "YOUR TOOLS",
        "Nobody tells you what is where, what it is, or whether a motion did what it should. You "
        "have to see it. " + pictures,
    ]
    if tier == EMBODIED:
        lines += [
            "You act by pointing at pixels of the last pictures. A pixel is [column, row], counted "
            "from the upper left corner. The arm goes to the place that the pixel shows. Nothing is "
            "certain to work: the hand closes where you point, whatever is there, and things can "
            "slip, fall or get pushed over. `ok` only means that the robot went through the motion. "
            "Look at the new pictures to see what came of it.",
            "It helps to stand right in front of a thing, to look at it closely with the wrist "
            "camera, and to point in that picture.",
            "While the robot drives, it keeps an open hand on its right, 1.15 m above the floor, "
            "where it hides nothing that is ahead. After a grasp it keeps the hand 40 cm in front, "
            "whether it holds something or not. What hangs there hides what is behind, and can bump "
            "against things. The fingers stay closed until `place` or `let_go` opens them.",
        ]
    if tier == MOTIONS:
        lines += [
            "You control the hand in numbers, in metres from the middle of the base on the floor. "
            "`point_at_pixel` tells where the things in the pictures are.",
        ]
    hand = "" if tier == EMBODIED else "what the thing in your hand is worth, "
    lines.append(f"The answers also hold the numbers that the game shows: what the cart holds, {hand}and what was just lost.")
    return lines
