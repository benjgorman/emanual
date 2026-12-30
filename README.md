# eManuAL

**He's read the instructions.** A game manual reader for [KNULLI](https://knulli.org) handhelds. Browse the PDF manuals on
your SD card by cover, pick up where you left off, and search the text inside them, including scanned pages.

![A bookcase of game manuals, cover out, with AL sitting on top](docs/screenshots/shelf.png)

The collection is looked after by eManuAL himself, a tiny instruction booklet who is delighted somebody is taking an
interest. He goes by **AL**. If you prefer to browse without him, you can turn off his comments or hide him in Settings.

## Features

### Browsing

- **Three layouts:** Bookshelf, List and Cover Flow.
- **Four sort orders:** A to Z, By system, Recently read first and Newest first.
- **Title search**, and an option to have AL choose a manual for you.
- **Games without manuals** can be shown too, so you can see what is missing.

### Reading

- **Landscape or portrait.** Turn the handheld to the left or right to fit a tall page on the screen. Once you set this in
  View options, the D-pad and left stick are remapped automatically, so up is still up.
- **Continuous scrolling**, with fit width, whole page and zoom up to 400%.
- **Page thumbnails** for the whole manual, so you can jump straight to a page.
- **Saved places and bookmarks.** Your position in each manual is saved automatically, and you can bookmark any page.
- **Display options:** original, warm or dim paper, three scrolling speeds and reduced animation.

| | |
|---|---|
| ![Cover Flow, with one cover in front and its neighbours angled away](docs/screenshots/flow.png) | ![A manual filling the screen](docs/screenshots/reader-page-turn.png) |
| ![Thumbnails of every page](docs/screenshots/pages.png) | ![The list layout, with titles and systems](docs/screenshots/list.png) |

### Searching scanned manuals

Most retro game manuals are scans, so their pages are images with no text to search. eManuAL includes
[Tesseract](https://github.com/tesseract-ocr/tesseract), an optical character recognition (OCR) engine, and runs it
entirely on the handheld.

- **It works in the background.** OCR starts when a manual has been open for ten seconds, or as soon as you search it. It
  processes one page at a time at low priority, so you can carry on reading.
- **You don't have to wait for it to finish.** Matches appear as pages are processed. You can open one and keep reading
  while the remaining pages are still being done.
- **Each page only needs processing once.** The text is saved after every page. If you close the manual, OCR stops, and
  continues from the same place next time you open it.
- **It only processes manuals you open.** Pages that already contain usable text are searched directly, without OCR.

On my RG35XX H it takes about five seconds a page, or roughly two minutes for a typical manual. It recognises printed
English, and may miss decorative lettering, handwriting and other languages.

### It never changes your manuals

eManuAL only reads your PDFs, and never goes online. It saves your settings, places, bookmarks, cover thumbnails and
recognised text in its own folder, and asks KNULLI to show its box art in the Tools menu.

The [guide](docs/GUIDE.md) covers the controls, the settings and how to remove eManuAL.

## Install

There is nothing else to install: eManuAL uses the Python, Pygame and Poppler that come with KNULLI, and Tesseract is in
the download.

1. Download the zip from [Releases](https://github.com/benjgorman/emanual/releases) and unzip it on your computer.
2. Open its `roms/tools` folder, and copy everything inside (`eManuAL.sh`, the `eManuAL` folder and the `images` folder)
   into `roms/tools` on your card:
   - **Over the network, with one or two cards:** in the `share` folder. Turn on SAMBA in KNULLI first, as described in
     [KNULLI's network guide](https://knulli.org/play/add-games/network-transfer/).
   - **One card, in a card reader:** on the `SHARE` partition.
   - **Two cards, in a card reader:** on the second card.
3. On the handheld, press **Start**, then choose **Game settings** and **Update gamelists**.
4. Open **Tools** and choose **eManuAL**. Its box art appears after you have opened it once.

If your computer cannot read the card, it may be formatted as ext4. Use the network instead.

If there is already an `images` folder in `roms/tools`, merge the two, so that your other tools keep their pictures.

To update, do the same again and replace the old files. Your settings, places and bookmarks are kept.

eManuAL does not include or download manuals. KNULLI can download them with its scraper, or you can add your own PDFs. The
guide explains [both](docs/GUIDE.md#getting-manuals).

## Testing and compatibility

I have only been able to test eManuAL on my own Anbernic RG35XX H, running KNULLI Scarab with two SD cards. KNULLI is the
only firmware it supports.

The layout adapts to 720 × 480, 720 × 720, 1024 × 768 and 1280 × 720 screens, but I have only simulated those on a desktop
computer. Single-card setups and external displays have not been tested on a real device either.

I would particularly like to hear from:

- RG CubeXX, RG34XX and TrimUI Brick owners
- anyone using a single SD card
- anyone using an external display

Please [open an issue](https://github.com/benjgorman/emanual/issues) to say what worked and what didn't, with your
handheld and KNULLI version.

## Development

With Python 3.12 and Poppler (`brew install poppler` or `apt install poppler-utils`), this opens the interface on your
computer, using a sample card of fictional manuals:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python dev/desktop.py
```

[AGENTS.md](AGENTS.md) describes the code and the other commands, including tests and packaging.
[CONTRIBUTING.md](CONTRIBUTING.md) explains how to send a change or make your own version.

## Related projects

[memROMry](https://github.com/benjgorman/memromry) is a read-only storage analyser that shows what is using the space on
your SD card. It also runs on KNULLI and is installed in the same way.

## Licence

The code is open source. AL and some of the other creative work are not, and have separate licences.

| | Licence | What that means |
|---|---|---|
| The code, icons and lettering | [GPL-3.0](LICENSE) | Open source. You can use, change and share it. If you share a changed version, you must share its source and [keep the credits](NOTICE) |
| AL, his lines, the logo and the box art | [AL's licence](emanual/character/LICENSE.txt) | Not open source. You can share them as part of eManuAL, including in a changed version of the app if AL himself is unchanged. Most other uses need permission |
| Sideways Sid and Iron Meridian, two of the fictional manuals in the screenshots | [Their own licence](dev/manuals/reserved/LICENSE.txt) | Not open source. You can share the manuals unchanged with eManuAL. Using the characters, stories or artwork for anything else needs permission |

The table is a summary, and the licences themselves have the full terms.

- **AL's licence** covers `emanual/character`, `images`, and the screenshots where they show him, the logo or the box art.
- **The two reserved manuals** are in `dev/manuals/reserved` and are not part of the app. The third manual, Oversteer, and
  the fictional NOVADISC 32 console are under GPL-3.0.
- **eManuAL runs without any of these files**, so you can [leave them out](CONTRIBUTING.md#making-something-else-from-it)
  of a project based on the code.

Third-party software:

- [Tesseract](https://github.com/tesseract-ocr/tesseract) and its English model are included under the
  [Apache License 2.0](emanual/tesseract/LICENSE_TESSERACT.txt).
- [Poppler](https://poppler.freedesktop.org) draws the pages. It is part of KNULLI and is not included here.
- The DejaVu fonts have [their own licence](emanual/fonts/LICENSE_DEJAVU.txt).

## Acknowledgements

- eManuAL was developed with AI assistance, using [Claude Code](https://claude.com/product/claude-code).
- The games and manuals in the screenshots are fictional, to avoid showing other people's copyrighted material. No games,
  BIOS files or commercial manuals are included.
- eManuAL is not affiliated with KNULLI or Anbernic.
