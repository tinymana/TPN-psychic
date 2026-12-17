"""The tarot engine: 78 cards, ten spreads, an honest shuffle, and what the cards mean together.
The writer never chooses the cards. They are drawn here first, and then somebody has to live with them."""
import json, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "cards.json"), encoding="utf-8") as f: CARDS = json.load(f)
CARD = {c["id"]: c for c in CARDS}; TOPICS = ("love", "career", "growth")
SPREADS = {
    "one": ("One-Card Reading", ["The card"]),
    "ppf": ("Past, Present and Future", ["The past", "The present", "The future"]),
    "triangle": ("The Love Triangle", ["You", "Your partner", "The situation"]),
    "ex": ("Should I Text My Ex?", ["Why you want to", "What you would get", "What to do instead"]),
    "yesno": ("Yes or No", ["The answer"]),
    "celtic": ("The Celtic Cross", ["Where you are", "What crosses you", "What is underneath", "What is behind you", "What is above you", "What is coming", "You, at the moment", "The people around you", "Hopes and fears", "How it settles"]),
    "week": ("The Week Ahead", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]),
    "truth": ("The Truth Spread", ["What you know", "What you suspect", "What you might be overlooking"]),
    "redflag": ("The Red Flag Reading", ["The flag you saw", "The flag you painted green", "Your own little flag"]),
    "special": ("Miss Linda's Special", []),
}
SPECIAL = ["What you told me", "What you did not tell me", "What your friends think", "What your grandmother would say", "What is in the fridge", "What you are pretending not to see", "What to wear", "Who to call back", "What to stop doing", "The good news", "The part you will argue with", "What Winston would do, so do the other thing"]
NO = {"tower", "devil", "moon", "cups-4", "cups-5", "cups-8", "pentacles-4", "pentacles-5", "swords-3", "swords-5", "swords-7", "swords-8", "swords-9", "swords-10", "wands-5", "wands-10"}
MAYBE = {"death", "hanged", "justice", "priestess", "hermit", "wheel", "cups-7", "pentacles-2", "pentacles-7", "swords-2", "swords-4", "wands-9"}


class Deck:
    """A full deck. Shuffled for real, and a card that's on the table can't come up again until the cards are gathered."""
    def __init__(s, rng=None, reversed_chance=.3): s.rng, s.chance = rng or random.SystemRandom(), reversed_chance; s.gather()

    def gather(s): s.cards = [c["id"] for c in CARDS]; s.shuffle()

    def shuffle(s): s.rng.shuffle(s.cards)

    def draw(s, n=1):
        if n > len(s.cards): raise ValueError(f"only {len(s.cards)} cards are left")
        return [{"id": s.cards.pop(), "rev": s.rng.random() < s.chance} for _ in range(n)]


def positions(spread, rng=None):
    if spread != "special": return list(SPREADS[spread][1])
    rng = rng or random.SystemRandom(); return rng.sample(SPECIAL, rng.choice((3, 3, 4, 5)))


def deal(spread, rng=None, reversed_chance=.3, tower=0.):
    """Shuffles, deals a spread, and says where each card landed. tower: how often the running gag slips the Tower on top when somebody asks about an ex. It's marked when it does."""
    rng = rng or random.SystemRandom(); d = Deck(rng, reversed_chance); P = positions(spread, rng); gag = rng.random() < tower
    if gag: d.cards.remove("tower"); d.cards.insert(len(d.cards) - rng.randrange(len(P)), "tower")
    out = [{**c, "pos": p} for c, p in zip(d.draw(len(P)), P)]
    for c in out:
        if gag and c["id"] == "tower": c["gag"] = True; c["rev"] = False
    return out


def name(c): return CARD[c["id"]]["name"] + (", reversed" if c.get("rev") else "")
def side(c): return "reversed" if c.get("rev") else "upright"
def meaning(c): return CARD[c["id"]][side(c)]
def says(c, topic="growth"): return CARD[c["id"]]["interpretations"][topic if topic in TOPICS else "growth"][side(c)]


def answer(c):
    """yes, no or maybe."""
    k = "maybe" if c["id"] in MAYBE else "no" if c["id"] in NO else "yes"; return {"yes": "maybe", "no": "maybe", "maybe": "no"}[k] if c.get("rev") else k


SUIT = {"Cups": "All these cups. This is about feelings, and somebody has been storing theirs in a cupboard.", "Pentacles": "Coins everywhere. This is a practical matter. Less moonlight, more calendar.", "Swords": "So many swords. You are thinking too much, and half of it is arguing.", "Wands": "All this fire. You have the energy. What you do not have is a list."}
def together(D):
    """What the cards say as a group: the pattern a reader would notice first. Returns a list, strongest first."""
    C = [CARD[c["id"]] for c in D]; n = len(D); out = []
    if n < 2: return out
    major = sum(c["arcana"] == "major" for c in C); rev = sum(bool(c.get("rev")) for c in D); suits = {}; nums = {}
    for c in C:
        if c["suit"]: suits[c["suit"]] = suits.get(c["suit"], 0) + 1
        if c["arcana"] == "minor": nums[c["number"]] = nums.get(c["number"], 0) + 1
    if major == n: out.append("Every one of those is a big card. The universe is not whispering today.")
    elif major * 2 > n: out.append("That is a lot of big cards for one little table. This one matters.")
    if rev == n: out.append("Every card is upside down. The whole deck is doing a handstand to get your attention.")
    elif rev == 0 and n >= 3: out.append("And every card standing up straight. They are on their best behavior for you.")
    s, k = max(suits.items(), key=lambda x: x[1], default=("", 0))
    if k * 2 > n and k >= 2: out.append(SUIT[s])
    court = sum(c["number"] in ("Page", "Knight", "Queen", "King") for c in C)
    if court >= 2 and court * 2 > n: out.append("Look at all these people on the table. Too many opinions in your business.")
    for k, v in nums.items():
        if v >= 2 and k in ("1", "10") : out.append("Two aces. Something wants to begin, and then something else wants to begin." if k == "1" else "Two tens. Something is finishing, and it is taking its time about it.")
    ids = {c["id"] for c in D}
    if {"sun", "moon"} <= ids: out.append("The Sun and the Moon at the same table. One of them is going to have to leave first.")
    if "death" in ids and "fool" in ids: out.append("An ending and a beginning, side by side. That is the same door, seen from two rooms.")
    if not out: out.append(("It starts one way and it ends another. Good. That is called a week." if n > 4 else "Put them in a row and they are having a conversation about you."))
    return out


SIGNS = [("Aries", "March 21 to April 19"), ("Taurus", "April 20 to May 20"), ("Gemini", "May 21 to June 20"), ("Cancer", "June 21 to July 22"), ("Leo", "July 23 to August 22"), ("Virgo", "August 23 to September 22"), ("Libra", "September 23 to October 22"), ("Scorpio", "October 23 to November 21"), ("Sagittarius", "November 22 to December 21"), ("Capricorn", "December 22 to January 19"), ("Aquarius", "January 20 to February 18"), ("Pisces", "February 19 to March 20")]
SIGN = {s: d for s, d in SIGNS}; ELEMENT = {s: ("Fire", "Earth", "Air", "Water")[i % 4] for i, (s, _) in enumerate(SIGNS)}
def sign(t): t = (t or "").strip().lower(); return next((s for s in SIGN if len(t) >= 3 and s.lower().startswith(t[:4] if len(t) > 3 else t)), None)
