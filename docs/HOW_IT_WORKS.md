# How it works

## What was reused

| From | Used for |
| --- | --- |
| FOILED! | Server, playout, schedule, memory, voice booth, writers' room checks, dashboard, installer |
| TPN News | Light baking, model packing, felt shader, reaching arms |
| Omar Knows | Reading the YouTube live chat |
| Your Weather Live | The voice model already on the PC |

None of those projects was changed. This show has its own folder, database, port (8012) and voice.

## A viewer's question, start to finish

1. **Chat.** `viewers.py` reads the live chat and picks out commands. It only listens while her show is on.
2. **Screening.** Rules check the words and the display name, every time, with or without Claude. Then, if there's a key, a small model takes a second look. If that second look fails, the question waits for a person.
3. **The draw.** `tarot/` shuffles all 78 cards and deals the spread. Nothing is dealt twice.
4. **The reading.** Claude writes it for the cards that were drawn. Code throws it out if a card is missing, out of order or wasn't dealt. If anything fails, `compose.py` gives the same cards a reading from the deck and the line banks.
5. **The voice.** Recorded on the PC, ahead of everything else in line.
6. **On air.** She's given the next chair. An invented letter gives up its place.

## What happens to a question

| Result | When | What she does |
| --- | --- | --- |
| Ready | It's clean | Reads it |
| Care | Illness, death, pregnancy, courts, debt, investments, mental health | Puts the cards away and answers kindly. The question isn't shown or repeated |
| Hold | Politics, a possible real name, somebody who may be a child | Nothing, until you approve it |
| Help | Somebody might be in danger | Never airs. The dashboard asks you to look now |
| Rejected | Slurs, links, numbers, addresses | Nothing |

Names that are rude or can't be said become "my mystery guest". What people typed is deleted after 7 days, or 30 for messages that needed a person.

## The running gag with the Tower

When somebody asks about an ex, the Tower is slipped into the spread 40% of the time (`tower_for_exes`). The reading history marks it. Every other card is an honest draw. Set it to 0 to switch the gag off.

## Cameras

1 main, 2 Miss Linda, 3 overhead, 4 crystal ball, 5 very close, 6 the card full screen, 7 wide. `studio/src/director.js` goes overhead when a card turns over, pushes in slowly on a surprise, and holds still after a foolish question.

## When something breaks

| Problem | What happens |
| --- | --- |
| Claude is down, slow or over budget | Readings come from the deck and the line banks |
| A line won't record | Three tries, then it plays with captions only |
| The next part isn't recorded yet | A recorded one goes out in its place |
| The show's server stops | The start file reopens it in 15 seconds, and the page carries on with the pilot |
| The page crashes | It reloads itself |

## Where everything came from

- Miss Linda, the parlour, the logo and the website pictures: supplied by Tiny Mana Studios
- The 78 card drawings: made for this show by `tools/deck.mjs`
- The card meanings and all the writing: original, on the traditional tarot meanings
- Sound effects and music beds: made by `tools/sound.py`. The telephone came from FOILED!
- Opening theme: made with ElevenLabs Music for this show
- Her voice: designed with ElevenLabs, copied on the PC by Chatterbox. The announcer is the one from FOILED!
- Fonts: Fraunces and Figtree, SIL Open Font License
