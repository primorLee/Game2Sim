def alpha(t):
    t.select('ore')
    t.open_lid()

    # Clear the near row's blues before carrying the yellows across it.
    transfers = [
        (.29085, -.08688, 2),
        (.29703,  .04651, 4),
        (.20547,  .17243, 3),
        (.20936,  .04551, 1),
    ]
    missed = []
    for x, y, slot in transfers:
        before = t.observe()['benchmark_score']
        t.pick_place(x, y, slot)
        t.wait(.5)
        state = t.observe()
        if state['done']:
            return
        if state['benchmark_score'] <= before:
            missed.append((x, y, slot))

    # Retry only if the expected colour is still present at the source.
    for x, y, slot in missed:
        state = t.observe()
        if state['benchmark_score'] >= 80 or state['done']:
            break
        u, v = {2: (259, 160), 4: (353, 165),
                3: (441, 100), 1: (352, 103)}[slot]
        patch = state['rgb'][v-12:v+12, u-12:u+12].astype(float)
        r, g, b = (patch[:, :, i] for i in range(3))
        color = (b > 1.35*g) & (b > 2*r) if slot % 2 == 0 else (
            (r > 2*b) & (g > 2*b) & (g > .6*r))
        if color.mean() > .25:
            t.pick_place(x, y, slot)
            t.wait(.5)

    state = t.observe()
    if not state['done'] and state['benchmark_score'] >= 80:
        t.press()
        t.wait(5)
