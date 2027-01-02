def play(robot):
    return robot(
        left=["carry", "slide", "fold", "L1", "L2"],
        right=["carry", "slide", "fold", 2.0, "R2", "R1"],
    )
