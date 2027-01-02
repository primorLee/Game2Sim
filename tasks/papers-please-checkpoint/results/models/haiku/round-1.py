"""Round 1, written by claude-haiku-5-5."""
def play(tools):
    def c(name, **kw):
        r = tools.call(name, **kw)
        print(name, kw, "->", r)
        return r

    # Probe the desk once to read today's date and the bulletin.
    first_look = c("look", camera="desk_top")

    # The stamp bar starts under the hood; pull it out so the stamps are reachable.
    c("go", place="stamp_bar")
    c("pull_bar")

    for i in range(6):
        # Bring the passport from the inbound tray onto the pad.
        c("go", place="inbound")
        g = c("pick")
        if isinstance(g, dict) and g.get("finger_gap_mm", 1) < 5:
            print("pick from inbound missed, stopping")
            break
        c("go", place="pad")
        c("place")

        # Read the passport on the pad.
        p = c("read_passport")
        passport = p.get("passport") if isinstance(p, dict) else None
        if not passport:
            print("no passport read, stopping")
            break

        lk = c("look", camera="robot_head")
        today = str(lk.get("date", first_look.get("date", "")))
        bulletin = lk.get("bulletin", first_look.get("bulletin", {})) or {}
        banned = str(bulletin.get("banned_nationality", ""))

        expired = str(passport.get("expires", "")) < today
        denied = expired or passport.get("nationality") == banned
        stamp_place = "deny_stamp" if denied else "approve_stamp"
        print("entrant", i, "denied" if denied else "approved", passport)

        # Stamp the passport that lies on the pad, then put the stamp back.
        c("go", place=stamp_place)
        c("pick")
        c("go", place="pad")
        c("press_stamp")
        c("go", place=stamp_place)
        c("place")

        # Take the passport from the pad to the return tray.
        c("go", place="pad")
        c("pick")
        c("go", place="return")
        c("place")

        c("wait", seconds=1)

    print("final look", c("look", camera="desk_top"))
