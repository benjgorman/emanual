# Working on eManuAL

A small reader for the game manuals already on a retro handheld. Python 3.12, Pygame 2.5.2 and
Poppler's command-line tools, all of which the firmware already has, and a copy of Tesseract that we
bring. Priorities, in order: the
manuals themselves, reading, controls, looking like [memROMry](https://github.com/benjgorman/memromry),
AL, text search.

## Commands

    python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/python -m pytest -q            # about two minutes; needs Poppler installed, and
                                             # Tesseract for one test
    .venv/bin/python dev/desktop.py          # interface with a pretend card
                                             # --scenario three, awkward, single, empty or missing
                                             # --root /path/to/card reads a real one
                                             # --pdf some.pdf opens one file
                                             # --size 1280x720 for a television, or another handheld
    .venv/bin/python dev/screenshots.py      # redraw docs/screenshots
    .venv/bin/python dev/art/build.py        # redraw the icons and the lettering, and AL if you have private/
    .venv/bin/python dev/manuals/build.py    # redraw the manuals in the screenshots; needs Chrome. Two
                                             # of the three also need private/
    .venv/bin/python dev/package.py          # build the release zip
    dev/ocr/build.sh                         # rebuild Tesseract for the handheld; needs Docker

Keys: arrows, A, B, X, Y, L and R for pages, - and = for zoom, S for Start, Tab for Select.

## Layout

| File | Job |
|---|---|
| `emanual/platforms.py` | The only place that knows firmware paths and buttons |
| `emanual/systems.py` | System names and playable file types |
| `emanual/library.py` | Finds manuals and the games they belong to |
| `emanual/pdf.py` | Runs Poppler. The only module that starts another program |
| `emanual/ocr.py` | Reads the words in the picture of a page, with the program in `tesseract/` |
| `emanual/loader.py` | Makes slow things on background threads and keeps the recent ones |
| `emanual/book.py` | One open manual: page shapes, pictures and words |
| `emanual/view.py` | Scrolling, zoom and places as plain geometry |
| `emanual/search.py` | Finds words and titles |
| `emanual/fold.py` | Tells which covers are a back and a front scanned together |
| `emanual/prefs.py` | Options, places, bookmarks, covers and saved words. The only module that writes |
| `emanual/al.py` | Chooses what AL says. His lines, and the poses that go with them, are in `character/lines.json` |
| `emanual/worker.py` | Looks at the card on a background thread |
| `emanual/gallery.py` | Makes and loads covers on background threads |
| `emanual/pad.py` | Controller input to actions |
| `emanual/sprites.py` | Loads the pixel art and plays AL's animations |
| `emanual/ui.py` | Fonts, colours and drawing |
| `emanual/shelf.py` | The collection, which is the only way to a manual, and the drawers behind Y and Select |
| `emanual/layouts.py` | How the collection looks: bookcase, list and Cover Flow |
| `emanual/screens.py` | What screens share, and the plain ones: keyboard, drawer, trouble, About |
| `emanual/reader.py` | The reader, and what opens on top of it when asked |
| `emanual/window.py` | The window, turning it, and the loading screen. Imports as little as it can, to appear early |
| `emanual/app.py` | Main loop and navigation |
| `emanual/tesseract/` | Built by `dev/ocr/build.sh`: Tesseract for 64-bit ARM, its English model and their licences |
| `emanual/art/` | The icons and lettering, built by `dev/art/build.py`. Change the drawings there, never the PNGs |
| `emanual/character/`, `images/` | AL, the logo and the box art, under AL's licence and not the GPL. All but `lines.json` are built by `dev/art/build.py` |
| `private/` | The scripts that draw them, and the manuals in `dev/manuals/reserved/`. Git ignores this folder, and it is never published or shipped |
| `dev/manuals/` | Oversteer, one of the three invented manuals in the screenshots, and what draws it. Change the drawings, never the PDFs |
| `dev/manuals/reserved/` | Sideways Sid and Iron Meridian, under their own licence and not the GPL |
| `dev/` | Desktop mode, pretend card, invented covers and PDFs, screenshots, packaging. Never shipped |

`platforms` to `worker` in that table must not import Pygame.

## Rules

- **Never change a manual**, or anything else in the library. eManuAL writes only in its own folder, from
  `prefs.py`. A test enforces it.
- **Leave the menu alone**, except that `eManuAL.sh` may ask it, at 127.0.0.1 only, to show our
  pictures beside our own entry. Never use the network for anything else.
- **Never hold a whole PDF in memory**, or unpack one onto the card. Ask for the pages near the reader.
- **Read a scan only while it is open**, after a glance's worth of time or as soon as someone searches it. One page at
  a time, never twice, and without a word about it until someone searches. Real text comes
  first. Never index the collection.
- **Keep the interface thread off the card.** Reading happens in `worker`, `gallery` and `book`.
- **The manuals are the stars.** Covers are never tinted or written on, one press opens one, and there are no
  statistics. Only a back and front scanned together are cropped, by `fold.py`, and only on the shelf.
- **Every main button is always written on the collection.** No hints that rotate or fade. Each does the same
  in all three layouts.
- **A red ribbon is the only mark on a cover.** It means that there is a page to go back to. The words under the cover
  say which.
- **Never leave the screen still while someone waits.** Whatever takes longer than a moment has a spinner, which turns
  with reduced motion too, only slower.
- **Everything that can open over a page also fits upright.** Use the canvas's own `wide`, `tall`, `head` and `foot`
  there, never `WIDTH` or `HEIGHT`.
- **Everything fits every screen in `demo.SCREENS`.** Lay things out in the canvas's measurements and draw through its
  methods, which use the real pixels. A page or a cover is made at the size it is shown, never enlarged: use `at`,
  `spot` and `put` for one. Tests draw every screen at each size.
- **Leave the page alone while someone is reading.** What a button shows goes away by itself, and scrolling
  clears the controls at once. A test enforces it.
- **AL can be hidden.** Every screen has to work without him: draw him only through `Canvas.al` and `bubble`.
- **AL looks after the collection.** He speaks now and then, steps aside, and never blocks input. New
  lines must fit the bubble; a test checks.
- Every text colour pairing needs 7:1 contrast, and colour is never the only cue.
- Everything that moves must respect reduced motion (`prefs.calm`).
- After changing a screen, run `dev/screenshots.py` and look at the result.
- Shared looks belong to both apps. If a change here would make the siblings drift apart, say so.

## Licence

The code is GPL-3.0-only, with the additional terms in `NOTICE`, which include memROMry's credit. New source files
start with the same two lines as the others.

AL, his lines, the logo and the box art have their own licence, in `emanual/character/LICENSE.txt`. Keep the two
apart: no drawing or line of his belongs in the code, and no code belongs in `emanual/character`. **Everything has
to work with that folder and `images/` deleted**, so that a fork can leave him out. A test enforces it. Take
changes to them only from Benjamin Gorman, or by written agreement.

The same goes for Sideways Sid and Iron Meridian, whose licence is `dev/manuals/reserved/LICENSE.txt`. Their characters,
stories, words and drawings stay in that folder and in `private/`. `dev/screenshots.py` has to work with the folder deleted.
Oversteer and the NOVADISC 32 are GPL.

 Do not bring in code, artwork or manuals that the GPL does not allow:
the pretend ones in `dev/` are all invented.

## Out of scope for 1.0

Downloading manuals, OCR languages other than English, accounts, sync, summaries, CBZ files, notes and highlights.
