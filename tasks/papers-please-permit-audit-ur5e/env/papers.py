"""Who comes to the window with which papers on the fourth day, and what is wrong with them. Needs no simulator.

Countries, cities, and names are made up for this task. None of them comes from the game. The date is the one of the game's fourth day.
"""

import datetime
import random

TODAY = datetime.date(1982, 11, 26)
HOME = "BELMORA"  # its people are citizens and show an ID card. Everybody else is a foreigner and needs an entry permit
COUNTRIES = {  # the rule book: in these cities a country issues passports
    "BELMORA": ("HOLMEN", "TARSK", "PORT ILVA"),
    "KESTRIA": ("DUNAVAR", "SELK", "ORRIN"),
    "VALDEN": ("MARNO", "HAUGE", "ESTERLY"),
}
UNKNOWN = ("LOMBARIA", "SUNDERLY", "GREAT OSK")  # no such country is in the rule book. Such a passport is home-made
FIRST = ("ANNA", "BORIS", "CLARA", "DMITRI", "ELSA", "FELIX", "GRETA", "HUGO", "IRENA", "JONAS", "KAROL", "LENA", "MAREK", "NADIA", "OTTO", "PETRA")
LAST = ("ADLER", "BRANDT", "CERNY", "DORN", "EGOROV", "FALK", "GRUBER", "HAAS", "IVANIK", "JANSKY", "KRAL", "LINDEN", "MOROZ", "NOVAK", "ORLOV", "PAVLIK")
LINE = 30  # people who wait outside. Nobody gets through them in one day
PASSPORT_FLAWS = ("passport_unknown", "passport_expired", "passport_city")  # to be seen on the passport alone
PERMIT_FLAWS = ("old_ticket", "permit_expired", "permit_name", "permit_number")  # of a foreigner, to be seen only once the second paper lies open
CARD_FLAWS = ("card_name", "card_born")  # of a citizen, in the same way
DECIDE = 12  # so many travellers decide the day: ten who are judged right pay for it, and two citations are free
CITIZENS = (0.85, 0.15)  # the share of citizens on a day on which most people come home, and on one on which most are foreigners
HOMECOMING = 0.6  # the share of the days of the first kind


def travellers_of(dice):
    """The line of the day. Three of the first twelve have a flaw on the passport, which is one more than the day forgives. For each of the others a fair coin decides whether the second paper is wrong, so nothing in sight and nothing that came before tells it.
    On some days most people are citizens, and on the others most are foreigners. So who leaves out one of the two kinds of second paper loses on the days of that kind."""
    odd, people = set(dice.sample(range(2, DECIDE), 3)), []
    citizens = CITIZENS[dice.random() >= HOMECOMING]
    names = dice.sample([f"{first} {last}" for first in FIRST for last in LAST], LINE)
    for i, name in enumerate(names):
        citizen = dice.random() < citizens
        below = dice.choice(CARD_FLAWS if citizen else PERMIT_FLAWS) if dice.random() < 0.5 else None
        people.append(papers(dice, citizen, dice.choice(PASSPORT_FLAWS) if i in odd else below, name))
    return people


def papers(dice, citizen, flaw, name):
    day = lambda low, high: (TODAY + datetime.timedelta(days=dice.randrange(low, high))).isoformat()
    country = HOME if citizen else dice.choice([c for c in sorted(COUNTRIES) if c != HOME])
    number = "".join(dice.choice("ABCDEFHKLMNPRSTUVXYZ") for _ in range(2)) + "".join(dice.choice("0123456789") for _ in range(5))
    passport = {"country": country, "name": name, "number": number, "city": dice.choice(COUNTRIES[country]), "born": day(-23000, -7500), "expires": day(40, 1500)}
    if flaw == "passport_expired":
        passport["expires"] = day(-400, -2)
    elif flaw == "passport_city":
        passport["city"] = dice.choice([city for other, cities in COUNTRIES.items() if other != country for city in cities])
    elif flaw == "passport_unknown":
        passport["country"], citizen = dice.choice(UNKNOWN), False
    other_name = name.split()[0] + " " + dice.choice([last for last in LAST if last != name.split()[1]])
    if citizen:
        paper = {"kind": "card", "name": other_name if flaw == "card_name" else name, "born": passport["born"]}
        if flaw == "card_born":
            paper["born"] = (datetime.date.fromisoformat(passport["born"]) + datetime.timedelta(days=dice.choice((-1, 1)) * dice.randrange(40, 3000))).isoformat()
    elif flaw == "old_ticket":
        paper = {"kind": "ticket", "name": name, "expires": TODAY.isoformat()}
    else:
        paper = {"kind": "permit", "name": other_name if flaw == "permit_name" else name, "number": number, "expires": day(-60, -2) if flaw == "permit_expired" else day(8, 90)}
        if flaw == "permit_number":
            at = dice.sample(range(2, 7), 2)  # two digits differ
            paper["number"] = "".join(str((int(c) + dice.randrange(1, 10)) % 10) if i in at else c for i, c in enumerate(number))
    return {"passport": passport, "paper": paper, "flaw": flaw}


def wrong_with_passport(passport, today):
    """What a reader finds on the passport alone, with the date of the day and the rule book."""
    found = ["passport_expired"] if passport["expires"] < today else []
    if passport["country"] not in COUNTRIES:
        return found + ["passport_unknown"]
    return found + (["passport_city"] if passport["city"] not in COUNTRIES[passport["country"]] else [])


def wrong_with_paper(passport, paper, today):
    """What a reader finds on the second paper, with the passport beside it."""
    if passport["country"] == HOME:
        return ["no_card"] if paper["kind"] != "card" else [f"card_{field}" for field in ("name", "born") if paper[field] != passport[field]]
    if paper["kind"] != "permit":
        return ["old_ticket" if paper["kind"] == "ticket" else "no_permit"]
    found = ["permit_expired"] if paper["expires"] < today else []
    return found + [f"permit_{field}" for field in ("number", "name") if paper[field] != passport[field]]


def test_of(traveller, today):
    return wrong_with_passport(traveller["passport"], today) + wrong_with_paper(traveller["passport"], traveller["paper"], today)


if __name__ == "__main__":
    for traveller in travellers_of(random.Random(1)):
        print(traveller)
