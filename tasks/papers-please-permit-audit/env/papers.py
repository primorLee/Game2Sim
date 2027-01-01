"""Who comes to the window with which papers, and what is wrong with them. Needs no simulator.

Countries, cities, and names are made up for this task. None of them comes from the game.
"""

import datetime
import random

COUNTRIES = {  # the list on the wall: in these cities a country issues passports
    "BELMORA": ("HOLMEN", "TARSK", "PORT ILVA"),
    "KESTRIA": ("DUNAVAR", "SELK", "ORRIN"),
    "VALDEN": ("MARNO", "HAUGE", "ESTERLY"),
}
FIRST = ("ANNA", "BORIS", "CLARA", "DMITRI", "ELSA", "FELIX", "GRETA", "HUGO", "IRENA", "JONAS", "KAROL", "LENA", "MAREK", "NADIA", "OTTO", "PETRA")
LAST = ("ADLER", "BRANDT", "CERNY", "DORN", "EGOROV", "FALK", "GRUBER", "HAAS", "IVANIK", "JANSKY", "KRAL", "LINDEN", "MOROZ", "NOVAK", "ORLOV", "PAVLIK")
PASSPORT_FLAWS = ("passport_expired", "passport_city")  # to be seen on the passport alone
PERMIT_FLAWS = ("permit_number", "permit_name", "permit_expired")  # to be seen only once the permit lies open
MIXES = ((2, 1, 2), (3, 1, 1), (2, 2, 1))  # travellers with a flaw below, with a flaw on top, and without any


def travellers_of(dice):
    """The date of the day and five travellers in a random order. At least two have a flaw that only the permit shows, one a flaw on the passport, and one none."""
    today = datetime.date(1984, 1, 10) + datetime.timedelta(days=dice.randrange(330))
    below, above, fine = dice.choice(MIXES)
    flaws = [dice.choice(PERMIT_FLAWS[:2])] + [dice.choice(PERMIT_FLAWS) for _ in range(below - 1)]  # one of them needs both papers side by side
    flaws += [dice.choice(PASSPORT_FLAWS) for _ in range(above)] + [None] * fine
    dice.shuffle(flaws)
    firsts, lasts = dice.sample(FIRST, 5), dice.sample(LAST, 5)
    return today.isoformat(), [papers(dice, today, flaw, f"{first} {last}") for flaw, first, last in zip(flaws, firsts, lasts)]


def papers(dice, today, flaw, name):
    day = lambda low, high: (today + datetime.timedelta(days=dice.randrange(low, high))).isoformat()
    country = dice.choice(sorted(COUNTRIES))
    number = "".join(dice.choice("ABCDEFHKLMNPRSTUVXYZ") for _ in range(2)) + "".join(dice.choice("0123456789") for _ in range(5))
    passport = {"country": country, "name": name, "number": number, "city": dice.choice(COUNTRIES[country]), "expires": day(40, 1500)}
    permit = {"name": name, "number": number, "expires": day(8, 90)}
    if flaw == "passport_expired":
        passport["expires"] = day(-400, -2)
    elif flaw == "passport_city":
        passport["city"] = dice.choice([city for other, cities in COUNTRIES.items() if other != country for city in cities])
    elif flaw == "permit_expired":
        permit["expires"] = day(-60, -2)
    elif flaw == "permit_name":
        permit["name"] = name.split()[0] + " " + dice.choice([last for last in LAST if last != name.split()[1]])
    elif flaw == "permit_number":
        at = dice.sample(range(2, 7), 2)  # two digits differ
        permit["number"] = "".join(str((int(c) + dice.randrange(1, 10)) % 10) if i in at else c for i, c in enumerate(number))
    return {"passport": passport, "permit": permit, "flaw": flaw}


def wrong_with_passport(passport, today):
    """What a reader finds on the passport alone, with the calendar and the list on the wall."""
    found = ["passport_expired"] if passport["expires"] < today else []
    return found + (["passport_city"] if passport["city"] not in COUNTRIES[passport["country"]] else [])


def wrong_with_permit(passport, permit, today):
    """What a reader finds on the permit, with the passport beside it."""
    found = ["permit_expired"] if permit["expires"] < today else []
    return found + [f"permit_{field}" for field in ("number", "name") if permit[field] != passport[field]]


def test_of(traveller, today):
    return wrong_with_passport(traveller["passport"], today) + wrong_with_permit(traveller["passport"], traveller["permit"], today)


if __name__ == "__main__":
    for seed in range(1, 4):
        print(travellers_of(random.Random(seed)))
