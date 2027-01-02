"""The plans. They share the same skills, such as drive, grip, and place, and differ in one decision.

If a plan gets its own way of gripping or driving, a comparison no longer tests the decision.
"""


def nothing(robot):
    """TODO Stands still until the level ends. Reviewers play it, and it shows other people how to connect a policy."""
    raise NotImplementedError


def win(robot):
    """TODO The plan that wins the original game."""
    raise NotImplementedError


def lose(robot):
    """TODO The plan that loses it, because of one decision."""
    raise NotImplementedError


def shortcut(robot):
    """TODO Something the original game does not allow, such as throwing, pushing along the floor, or blocking a character."""
    raise NotImplementedError
