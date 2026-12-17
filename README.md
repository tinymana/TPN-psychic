# Deh Card Don't Lie

**Deh card don't lie, darling. People do.** A felt psychic named Miss Linda reads tarot, answers viewers and argues with her crystal ball on The Puppet Network.

The show writes, records, directs and airs itself, half an hour at a time. Viewers can walk into it from the live chat.

| Path | What it is |
| --- | --- |
| `episodes/` | Scripts in plain text. `pilot/` is the first half hour, `shelf/` is extra, `mine/` is yours |
| `parlour/` | The show itself, on the streaming PC: deck, viewers, schedule, memory, voices, writers' room, dashboard |
| `parlour/tarot/` | 78 cards with their meanings (`cards.json`), ten spreads and the shuffle |
| `parlour/lines.py` | Her stock of greetings, flags, fortunes, dreams and letters. Add to any list |
| `parlour/bible/` | Who she is, and the rules of the show |
| `studio/` | The live 3D parlour: Miss Linda, cameras, cards, graphics |
| `index.html`, `site/` | The website |
| `web/` | The website's question box (not switched on yet) |
| `settings.json` | Block length, budget, viewer rules |
| `docs/HOW_IT_WORKS.md` | How the parts fit, safety rules, and where everything came from |

## Run it on the streaming PC

In PowerShell:

    irm https://raw.githubusercontent.com/tinymana/TPN-psychic/main/install.ps1 | iex

It borrows the free voice maker that came with Your Weather Live. The pilot takes a few minutes to record. Then in OBS add a **Browser source**, 1920 x 1080, with "Control audio via OBS" on:

    http://127.0.0.1:8012/studio/?obs

The producer's dashboard is http://127.0.0.1:8012/

## Try it anywhere, free

Run `start_demo.sh` (or `START_DEMO.bat`) and open http://127.0.0.1:8012/studio/ . It's the whole show with captions and no voices, and it needs only Python. `studio/?demo` plays just the pilot, with no server at all.

## Viewers

Type these in the live chat: `!tarot your question`, `!love`, `!career`, `!money`, `!yesno`, `!daily`, `!ex`, `!zodiac Leo`, `!compatibility Leo Pisces`, `!crystalball`, `!fortune`, `!truth`, `!redflag`, `!week`, `!celtic`, `!special`.

She needs a free YouTube Data API key to read the chat. Paste it on the dashboard. The key Omar uses works.

Each viewer can ask every 20 minutes, 12 can wait at once, and the same question isn't taken twice in an hour. After three viewers in a row the show goes back to its program. All of that is in `settings.json`.

## The dashboard

- **Waiting room:** who's asking, and buttons to approve, move up or remove. Choose automatic, approve each one, or off
- **Cameras:** seven of them. Pick one and it stays until you press Auto
- **Ask her something:** send in a question yourself
- **Deal the cards yourself:** pick the spread and any cards you want
- **Run it by hand:** she waits for you between parts
- Reading history, running jokes, her memory, the log, sound and frame rate

## Write a segment yourself

Copy a file from `episodes/pilot` into `episodes/mine`, change it and restart the show. The format is explained at the top of `parlour/script.py`.

## Costs

Without a Claude key the show is free. Readings come from the deck and her own lines. With one, each viewer gets a reading written for them by Haiku, the cheap model. `daily_usd` is a hard stop, set to 25 cents. `new_segments_per_day` is 0, because new episodes are written in the Claude app and arrive with updates. The show finds the keys REDACTED and Omar already use by itself; put a line for the key in `.env` to use another one, or an empty one to use none.

## Change it

    npm install && npm run build && npm test

The models come from `Deh_Card_Dont_Lie.blend` (with Miss Linda's new name). See the top of each file in `tools/`.

For entertainment purposes only. A Tiny Mana Studios production.
