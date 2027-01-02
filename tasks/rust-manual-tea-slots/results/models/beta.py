def beta(t):
    t.select("ore")
    t.open_lid()
    transfers = (
        (.20936, .04551, 1),
        (.29085, -.08688, 2),
        (.20547, .17243, 3),
        (.29703, .04651, 4),
    )
    for x, y, slot in transfers:
        t.pick_place(x, y, slot)
    t.press()
    t.wait(5)
