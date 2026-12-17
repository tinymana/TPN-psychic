"""Turns major.txt and minor.txt into cards.json, the deck's database.   python parlour/tarot/build.py"""
import json, os, re
H = os.path.dirname(os.path.abspath(__file__)); SUITS = {"cups": ("Cups", "Water", "feelings, love and family"), "pentacles": ("Pentacles", "Earth", "work, home and everyday things"), "swords": ("Swords", "Air", "thoughts, words and trouble"), "wands": ("Wands", "Fire", "energy, ambition and adventure")}
def read(f):
    out = []
    for raw in open(os.path.join(H, f), encoding="utf-8"):
        s = raw.strip()
        if not s or s[0] == "#": continue
        if s[0] == ">":
            k, name, num, *suit = s[1:].split("|"); out.append({"id": k, "name": name, "arcana": "minor" if suit else "major", "suit": SUITS[suit[0]][0] if suit else None, "number": num, **({"element": SUITS[suit[0]][1], "domain": SUITS[suit[0]][2]} if suit else {})}); continue
        k, *v = s.split("|"); c = out[-1]
        if k == "sym": c["symbolism"] = v[0]
        elif k == "mean": c["upright"], c["reversed"] = v
        else: c.setdefault("interpretations", {})[{"love": "love", "work": "career", "grow": "growth"}[k]] = dict(zip(("upright", "reversed"), v, strict=True))
    return out
if __name__ == "__main__":
    C = read("major.txt") + read("minor.txt"); assert len(C) == 78 and len({c["id"] for c in C}) == 78
    for c in C: assert set(c["interpretations"]) == {"love", "career", "growth"} and all(len(x) > 8 for d in c["interpretations"].values() for x in d.values()), c["id"]
    L = [x for c in C for d in c["interpretations"].values() for x in d.values()]; assert len(set(L)) == len(L)
    with open(os.path.join(H, "cards.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(C, f, ensure_ascii=False, indent=1)
    print(len(C), "cards,", len(L), "readings,", sum(x.lower().count("darling") for x in L), "darlings")
