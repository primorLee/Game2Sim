"""The sets of tools that a model can be given, as JSON schemas for function calling."""

from __future__ import annotations

from typing import Any

EMBODIED = "embodied"  # only pictures to see with, and places in them to act at
MOTIONS = "motions"  # poses of the hand, in numbers
SKILLS = "skills"  # whole skills, and a list of what is where
TIERS = EMBODIED, MOTIONS, SKILLS

CAMERAS = "head", "wrist"
PICTURE_SIZE = 640, 480
WIDEST_CM = 8.0  # between the fingertips

NUMBER = {"type": "number"}


def tools(tier: str, things: tuple[str, ...] = (), rooms: tuple[str, ...] = (), buttons: tuple[str, ...] = ()) -> list[dict]:
    """`things`, `rooms` and `buttons` are names, which only the skills need."""
    if tier == EMBODIED:
        return [*_base(), *_pointing(), *_always()]
    if tier == MOTIONS:
        return [*_base(), *_hand(), *_always()]
    return [*_skills(things, rooms, buttons), *_always()]


# ---------------------------------------------------------------- with the base and the cameras


def _base() -> list[dict]:
    return [
        _tool(
            "drive",
            "Drive to a point of the map and turn there. The base finds its way around what stands "
            "on the floor, and around a platform whose press is about to come down. It needs 29 cm "
            "of room to all sides, and some for the hand, so it may stop beside the point. The hand "
            "is raised and drawn in first, for which the base may go back a little. What the hand "
            "holds comes along. Not with the cart.",
            ("to", "facing"),
            to=_vector(2, "x and y on the map, in metres."),
            facing={**NUMBER, "description": "Degrees on the map: 0 is along x, 90 is along y."},
        ),
        _tool(
            "step",
            "Move the base a little in a straight line, and turn it. The hand stays as it is, seen "
            "from the base. Nothing is avoided: the robot stops when something holds it up. Not "
            "with the cart.",
            (),
            ahead_cm=_between(-100, 100, "Back if negative. 0 if omitted."),
            left_cm=_between(-100, 100, "To the right if negative. 0 if omitted."),
            turn_degrees=_between(-180, 180, "To the left, seen from above. 0 if omitted."),
        ),
        _tool(
            "push",
            "With the hand on the bar of the cart: turn on the spot, around the middle between the "
            "robot and the cart, until the cart points to a place, and then go straight until the "
            "middle of the cart is there. Or go straight ahead or back by some metres. Nothing is "
            "avoided. Give one of the two. Anything else on wheels that has such a bar is "
            "pushed in the same way, but turns around its own middle.",
            (),
            to=_vector(2, "x and y on the map, in metres."),
            metres=_between(-6, 6, "Ahead, or back if negative."),
        ),
        _tool(
            "look",
            "Turn the head camera. It looks straight ahead again whenever the robot drives.",
            (),
            left_degrees=_between(-170, 170, "To the right if negative. 0 if omitted."),
            down_degrees=_between(-30, 80, "Up if negative. 28 if omitted, which shows what the robot carries."),
        ),
    ]


# ---------------------------------------------------------------- at places in the pictures


def _pointing() -> list[dict]:
    camera = {
        **{"type": "string", "enum": list(CAMERAS)},
        "description": "The picture that the pixels are in. It is the one in the last answer.",
    }

    def pixel(description: str) -> dict:
        return _vector(2, f"[column, row] in the picture: {description}", "integer")

    def pointing(name: str, description: str, required: tuple[str, ...], **properties) -> dict:
        return _tool(name, description, ("camera", *required), camera=camera, **properties)

    return [
        pointing(
            "go_to",
            "Drive to a spot on the floor that you point at, and turn towards another place in the "
            "same picture. The base finds its way as with `drive`. Not with the cart.",
            ("floor", "face"),
            floor=pixel("where the middle of the base should stop."),
            face=pixel("what the robot should look at from there."),
        ),
        pointing(
            "look_closely",
            "Hold the hand so that the wrist camera looks down at a place. In its picture, up is "
            "then away from the robot, and the fingertips are at the lower edge.",
            ("at",),
            at=pixel("what to look at."),
            from_cm=_between(15, 60, "How far the camera is from it. 25 if omitted."),
        ),
        pointing(
            "grasp",
            "Lower the open hand over a thing, close the fingers and raise the hand. Point at two "
            "places on opposite sides of the thing, or of a part of it, at most 8 cm apart. The "
            "fingers come down 8 cm apart, with their middle between these places, and close along "
            "the line from one to the other. The bar of the cart is taken in the same way, from in "
            "front of it and from behind it. The hand then stays on it. Not with fingers that are "
            "still closed from the last grasp.",
            ("finger_a", "finger_b"),
            finger_a=pixel("beside the thing, where one finger closes from."),
            finger_b=pixel("on its other side, where the other finger closes from."),
            depth_cm=_between(
                0.5,
                8,
                "How far the fingertips reach below the highest point between them. 4 if omitted. "
                "They stop earlier if they touch something.",
            ),
        ),
        pointing(
            "place",
            "Carry what the hand holds over a place, lower it until it touches something, let go "
            "of it and raise the hand. If the hand cannot get down so far, it does not let go. It "
            "comes in 35 cm above the place, so this works up to a height of about 1 m.",
            ("at",),
            at=pixel("where it goes."),
            held=pixel(
                "a part of the thing in the hand. This part of it is brought over `at`. If "
                "omitted, the middle between the fingertips is."
            ),
            held_camera={
                **{"type": "string", "enum": list(CAMERAS)},
                "description": "The picture that `held` is in, if it is not the same one.",
            },
            turn_degrees=_between(
                -180, 180, "Turn the thing by so much first, to the left as seen from above."
            ),
        ),
        pointing(
            "press",
            "Close the fingers, push straight down at a place with them, and raise the hand.",
            ("at",),
            at=pixel("what to press."),
        ),
        _tool("let_go", "Open the hand where it is and raise it straight up."),
    ]


# ---------------------------------------------------------------- with numbers


def _hand() -> list[dict]:
    fingers = _between(0, WIDEST_CM, "How far apart the fingertips should be. 0 squeezes.")
    return [
        _tool(
            "move_hand",
            "Move the grip point, which is the middle between the fingertips, in a straight line "
            "to a position. The fingers point down. Nothing is avoided on the way.",
            ("to",),
            to=_vector(3, "Metres from the middle of the base on the floor: ahead, left, up."),
            yaw_degrees=_between(
                -170,
                170,
                "Turn of the hand, to the left as seen from above. At 0 the fingers close from "
                "side to side. Kept if omitted.",
            ),
            speed=_between(0.02, 1.0, "m/s. 0.3 if omitted."),
        ),
        _tool(
            "move_hand_by",
            "Move the grip point by an offset from where it is now.",
            ("by",),
            by=_vector(3, "Metres: ahead, left, up."),
            turn_degrees=_between(-170, 170, "Turn the hand by so much on the way."),
            speed=_between(0.02, 1.0, "m/s. 0.3 if omitted."),
        ),
        _tool("set_fingers", "Open or close the fingers.", ("apart_cm",), apart_cm=fingers),
        _tool(
            "point_at_pixel",
            "Find the place that a pixel of the last pictures shows, in metres from the middle of "
            "the base on the floor: ahead, left, up. Takes no time in the game.",
            ("camera", "pixel"),
            camera={"type": "string", "enum": list(CAMERAS)},
            pixel=_vector(2, "[column, row] in the picture.", "integer"),
        ),
    ]


# ---------------------------------------------------------------- whole skills


def _skills(things: tuple[str, ...], rooms: tuple[str, ...], buttons: tuple[str, ...]) -> list[dict]:
    return [
        _tool("take_cart", "Drive to the cart and take its bar. The hand must be empty."),
        _tool(
            "push_cart",
            "Push the cart to the middle of a room, or onto the platform of an extraction room.",
            ("room",),
            room={"type": "string", "enum": list(rooms)},
        ),
        _tool("leave_cart", "Let go of the cart."),
        _tool(
            "fetch",
            "Drive to a thing and take it. The hand must be empty.",
            ("thing",),
            thing={"type": "string", "enum": list(things)},
        ),
        _tool("stow", "Bring what the hand holds to the cart and put it in."),
        _tool("put_down", "Lower what the hand holds to the floor in front of the robot and let go of it."),
        _tool(
            "press_button",
            "Drive to a button and press it. The hand must be empty.",
            ("button",),
            button={"type": "string", "enum": list(buttons)},
        ),
    ]


def _always() -> list[dict]:
    return [_tool("wait", "Do nothing for some seconds.", ("seconds",), seconds=_between(0.1, 60, "How many."))]


# ---------------------------------------------------------------- schemas


def _tool(name: str, description: str, required: tuple[str, ...] = (), **properties) -> dict:
    return {
        "name": name,
        "description": description,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": list(required),
            "additionalProperties": False,
        },
    }


def _between(low: float, high: float, description: str) -> dict:
    return {**NUMBER, "minimum": low, "maximum": high, "description": description}


def _vector(length: int, description: str, of: str = "number") -> dict:
    return {
        "type": "array",
        "items": {"type": of},
        "minItems": length,
        "maxItems": length,
        "description": description,
    }


def fault(arguments: Any, schema: dict) -> str | None:
    """What is wrong with the arguments of a call, or None. Knows only what the tools above use."""
    if not isinstance(arguments, dict):
        return "The arguments have to be an object."
    known = schema["properties"]
    for name in schema["required"]:
        if name not in arguments:
            return f"`{name}` is missing."
    for name, value in arguments.items():
        if name not in known:
            return f"There is no `{name}` here. Possible are: {', '.join(known) or 'none'}."
        if problem := _wrong(value, known[name]):
            return f"`{name}` {problem}."
    return None


def _wrong(value: Any, schema: dict) -> str | None:
    kind = schema["type"]
    if kind == "string":
        allowed = schema["enum"]
        return None if value in allowed else f"has to be one of: {', '.join(allowed)}"
    if kind == "array":
        length = schema["minItems"]
        if not isinstance(value, (list, tuple)) or len(value) != length:
            return f"has to be a list of {length} numbers"
        return next((p for part in value if (p := _wrong(part, schema["items"]))), None)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or abs(value) == float("inf"):
        return "has to be a number"
    if kind == "integer" and value != int(value):
        return "has to be made of whole numbers"
    low, high = schema.get("minimum", -float("inf")), schema.get("maximum", float("inf"))
    return None if low <= value <= high else f"has to be between {low:g} and {high:g}"
