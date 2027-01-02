"""Round 1, written by claude-sonnet-5-5."""
def play(tools):
    c = tools.call
    date = "1988-07-16"
    banned = "sulvia"
    try:
        info = c("look", camera="desk_top")
        print(info)
        d = info.get("date")
        if isinstance(d, str) and re.match(r"\d{4}-\d\d-\d\d", d):
            date = d
        b = info.get("bulletin", {})
        if isinstance(b, dict) and b.get("banned_nationality"):
            banned = str(b["banned_nationality"]).lower()
    except Exception as e:
        print("look failed", e)

    # expose the stamps
    c("go", place="stamp_bar")
    print(c("pull_bar"))
    c("release")

    for i in range(6):
        # bring passport from inbound to pad
        c("go", place="inbound")
        print(c("pick"))
        c("go", place="pad")
        c("place")
        r = c("read_passport")
        print(r)
        p = r.get("passport")
        if not p:
            c("wait", seconds=2)
            continue
        deny = (p["nationality"].lower() == banned) or (p["expires"] < date)
        stamp = "deny_stamp" if deny else "approve_stamp"
        c("go", place=stamp)
        print(c("pick"))
        c("go", place="pad")
        print(c("press_stamp"))
        c("go", place=stamp)
        c("place")
        c("go", place="pad")
        print(c("pick"))
        c("go", place="return")
        c("place")
    print(c("look", camera="player"))
