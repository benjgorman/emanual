# eManuAL

**He's read the instructions.** Read the game manuals already on your retro handheld, comfortably, on
the handheld itself. Made for the **Anbernic RG35XX H** running **KNULLI Scarab**.

![A bookcase of game manuals, cover out, with AL sitting on top](docs/screenshots/shelf.png)

Every manual on your card, cover out. Pick one up with a single button. While you read, the controls step
aside and leave you the page.

The collection is looked after by eManuAL himself, a tiny instruction booklet who is delighted somebody is
taking an interest. He goes by **AL**.

- Flick through a whole manual without stopping between pages. Zoom, pan, see every page at once, or turn the
  handheld upright to fit a whole page.
- Browse a bookshelf, a compact list, or covers that flow past.
- Put a manual down whenever you like. AL keeps your place, and you can add bookmarks of your own.
- Sort by title, by system, by what you read last or by what is new. Search by title, or let AL choose one
  for you.
- Search the words inside any manual, scans included. AL reads them for you, entirely on the handheld.

It never changes your manuals and never goes online.

| | |
|---|---|
| ![Covers flowing past, one in front and its neighbours angled away](docs/screenshots/flow.png) | ![A manual filling the screen](docs/screenshots/reader-page-turn.png) |
| ![Every page at once](docs/screenshots/pages.png) | ![Titles and systems in a list](docs/screenshots/list.png) |

## Install

1. Download the zip from [Releases](https://github.com/benjgorman/emanual/releases).
2. Unzip it, and copy everything in its `roms/tools` folder into `roms/tools` on your card. That is in
   the `share` folder over the network, or on your second card.
3. On the handheld, press **Start**, then **Game settings** and **Update gamelists**.
4. Open **Tools** and choose **eManuAL**. Its box art appears once you have opened it.

It should also run on KNULLI's other handhelds and fill their screens, such as the RG CubeXX, the RG34XX and the
TrimUI Brick. Nobody has tried it on one yet, so please [say how it goes](https://github.com/benjgorman/emanual/issues).

No manuals yet? KNULLI can download them: see the [guide](docs/GUIDE.md), which also covers the
controls and how to remove eManuAL.

## Develop

With Python 3.12 and Poppler (`brew install poppler` or `apt install poppler-utils`), this opens a
pretend card full of invented manuals:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python dev/desktop.py
```

[AGENTS.md](AGENTS.md) covers the code and the other commands, and [CONTRIBUTING.md](CONTRIBUTING.md) says how to
send a change or start a version of your own.

## Family

eManuAL is a sibling of [memROMry](https://github.com/benjgorman/memromry), which shows what is
filling your card. They share a look, a way of working and a sense of humour.

## Licence

**The software is a gift to the community. AL is on loan to the library.**

| | Licence | What that means |
|---|---|---|
| The code, icons and lettering | [GPL-3.0](LICENSE) | Open source. Use it, change it and share it. If you share a changed version, share its source and [keep the credit](NOTICE) |
| AL, his lines, the logo and the box art | [AL's licence](emanual/character/LICENSE.txt) | Not open source. Share them freely as part of eManuAL, changed versions included. Ask before using them for anything else |
| Sideways Sid and Iron Meridian, two of the pretend manuals in the pictures | [Their own licence](dev/manuals/reserved/LICENSE.txt) | Not open source. Share the manuals unchanged with eManuAL. Ask before using the characters, stories or artwork for anything else |

Everything under AL's licence is in `emanual/character`, `images` and the screenshots. The two manuals are in
`dev/manuals/reserved`, and are not part of the app. eManuAL runs without any of them, so a project of your own can
[leave them out](CONTRIBUTING.md#making-something-else-from-it) and keep the rest. The third manual, Oversteer, is under
the GPL, and so is the NOVADISC 32, the console that never was.

The DejaVu fonts have
[their own licence](emanual/fonts/LICENSE_DEJAVU.txt). Pages are drawn by
[Poppler](https://poppler.freedesktop.org), which is part of KNULLI and not included here. Scans are
read by [Tesseract](https://github.com/tesseract-ocr/tesseract), which is included under
[the Apache License 2.0](emanual/tesseract/LICENSE_TESSERACT.txt).

Not affiliated with KNULLI or Anbernic. Includes no games, BIOS files or real manuals: the ones in the pictures are invented.
