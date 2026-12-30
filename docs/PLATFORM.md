# Platform notes: KNULLI Scarab on the RG35XX H

Findings that shaped eManuAL, gathered before it was written. Paths refer to
[knulli-linux](https://github.com/knulli-cfw/knulli-linux) at tag `20260511`, the Scarab release, and
to the EmulationStation fork it builds. Most of this comes from reading source code. The versions, the
library and the speeds below were then confirmed over SSH on an RG35XX H running Scarab 2026/05/11,
without using its screen. What memROMry confirmed there (buttons, launching from Tools) is in
[its own notes](https://github.com/benjgorman/memromry/blob/main/docs/PLATFORM.md) and is not repeated.

The checklist at the end shows what still has to be tried by hand.

## Drawing PDFs

KNULLI's EmulationStation needs Poppler for its own manual viewer, so its build selects Poppler
22.12.0 with the command-line tools, JPEG and JPEG 2000 (`knulli-emulationstation/Config.in`).
eManuAL uses three of those tools and adds nothing to the download.

| Option | Verdict |
|---|---|
| **Poppler's tools** | Already there, maintained with the firmware, and a crash on a bad PDF cannot take eManuAL with it |
| PyMuPDF | Fast, but AGPL and a large compiled library to bundle and keep matched to the firmware |
| pypdfium2 | Permissive licence, but also a compiled library to bundle |
| Calling libpoppler directly | Its C++ interface changes between versions |

Starting a program for each page costs a little time, which is why pages are prepared ahead.

**Licences.** Poppler is GPL-2.0-or-later. eManuAL runs it as a separate program and does not
distribute it. Pygame (LGPL) and Python are also the firmware's own. The only third-party files in the
zip are the DejaVu fonts and the program that reads scans, below. Both come with their licences.

## Why the built-in viewer is tiring

`ApiSystem::extractPdfImages` turns every page into a 96 dpi JPEG in a temporary folder before
showing them as separate pictures, and makes a fresh 300 dpi copy for each zoom. eManuAL asks
`pdftoppm` for one page at exactly the size it will be shown, through a pipe, so nothing is written
to the card and nothing is scaled twice.

## Reading scans

Scarab has no text recognition of its own: none of the package choices in KNULLI, or in the Batocera it is
built on, mention Tesseract, Leptonica, Ocrad or GOCR. So eManuAL brings one. These were tried on the same six pages, invented but as dense as real ones
and badly scanned, using one core of an Apple computer:

| Option | Words found | A page | Verdict |
|---|---|---|---|
| **Tesseract 5.5.6, `tessdata_fast`** | 99% | 1.2 to 2.1 s | 3.6 MB program, 4.1 MB model, 32 MB of memory. Apache-2.0 |
| GOCR 0.52 | 77% | 1.4 s | Too many words missed |
| Ocrad 0.29 | 42% | 0.07 s | Very quick, but misses most small print |
| PaddleOCR and similar | Not tried | | Needs a neural network runtime several times the size of all of this |

- `dev/ocr/Dockerfile` builds Tesseract from the official sources as one file with every library inside, so
  it does not depend on the firmware's own and an update cannot break it. Picture formats, the old
  recognition engine, PDF output, networking and threads are left out. Building it twice gives the same file.
- `pdftoppm` draws the page in grey through a pipe and Tesseract reads it from another, so nothing is
  unpacked onto the card. Two million pixels a page is enough. Fewer lost words in small print, and more
  took longer without finding any. A spread gets twice as many, because it is two pages.
- One page is read at a time, on one core and at low priority, which leaves three for the interface.
  Tesseract can share a page between cores, but three made it only 1.5 times quicker, and five times
  slower than one core as soon as anything else kept a core busy. Someone scrolling would do that.
- White text on dark pages is read as well. Turning that off is a quarter quicker, but lost one word in eight.
- A page's own text is used if it has at least 40 letters and is mostly letters. Less than that is usually
  a stamp from whoever scanned it, and anything stranger is a font that does not say what its letters are.
- The words are saved after every page, by page number, with the size and time of the PDF.

Measured with 1.0.0-rc.3 on the RG35XX H, off screen, with the scans on a real card:

| | |
|---|---|
| Manuals that need reading | 79 of 87 have no usable text at all, and the other 8 have it on nearly every page |
| 20 pages of a PlayStation manual (Ape Escape) | 93 s. 4.6 s a page on average, 10.7 s at worst |
| 48 pages of Worms Armageddon | 198 s, 4.1 s a page |
| "grenade" in Worms Armageddon | Pages 14, 15, 28 and 32, the first after about a minute |
| Drawing a page to be read | 0.5 s of the time above |
| Keyboard ready after pressing X | 0.07 s, with reading under way |
| Searching again another day | 0.06 s until the saved words are ready |
| Scrolling while AL reads | No different: 5 ms a frame typically, 8 ms at worst |
| Memory | 110 MB at most, with Tesseract, Poppler and eManuAL together |
| Saved words | About 1 KB a page |

The four words tried in Worms Armageddon (grenade, bazooka, ninja rope, holy hand) were found on exactly
the pages that a computer finds by reading it at almost twice the size. A page from each of 13 other
scans, from Mega Drive to PlayStation, was readable too, including white text over artwork. The poorest
was WipEout 2097, which prints small text across its illustrations. Accents are lost in other languages,
which does not matter because search ignores them.

**Licences.** Tesseract and its model are Apache-2.0, which allows sharing them alongside GPL-3.0 code.
Leptonica is BSD-2-Clause and musl is MIT. Their licences are in `emanual/tesseract`. The GCC
runtime libraries inside it are GPL-3.0 with an exception that allows them in any program.

## Finding manuals

- The scraper saves `roms/<system>/manuals/<game>-manual.pdf` and adds `<manual>` to `gamelist.xml`,
  either relative (`./manuals/…`) or absolute (`/userdata/…`).
- EmulationStation also accepts `<game>.pdf`, so eManuAL does too.
- Details scraped since the menu last wrote its lists wait in
  `system/configs/emulationstation/recovery/<system>/`. Each file names the size of the list it
  belongs to in `parentHash`, and is ignored if that no longer matches.
- EmulationStation can show `.cbz` manuals as well. eManuAL does not.

## Memory and speed

- About 72 MB of pages is kept: those on screen, three ahead and one behind, then whatever was used
  most recently. No picture is larger than 5.5 million pixels. Past that, the page is enlarged.
- A cover is made by one `pdftoppm`, as a JPEG 420 pixels long, and kept in eManuAL's own folder. The
  shelf needs those in view first, then the shelves either side, then the rest when it has nothing
  better to do. It stops while someone is reading. About 24 MB of covers is kept in memory, or 54 MB on a
  screen with half as many pixels again in each direction.
- Two pages are prepared at once, and work on pages that have been scrolled past is stopped.

Measured with 1.0.0-rc.1 on the RG35XX H, off screen, with a real card holding 87 scraped manuals (2,570 pages):

| | |
|---|---|
| Finding every manual | 0.3 s |
| Opening a manual | 0.2 to 0.3 s, and 1.6 s for the slowest of three tried |
| Preparing a page, fit width | 0.15 s typically, 1.3 s at worst (12 manuals) |
| Preparing a page, 200% | 0.3 s typically, 1.4 s at worst |
| Drawing one frame of scrolling | 5 to 9 ms typically, 20 ms at worst; about 55 frames a second |
| Pages reached before they were ready | None, scrolling at the steady speed |
| Memory | 42 MB at first, 132 MB at most while zoomed in |

The shelf was measured the same way with 1.0.0-rc.2:

| | |
|---|---|
| Covers in view, the first time ever | 1.0 s after starting |
| Covers in view, every time after that | 0.65 s after starting |
| Making all 87 covers | 8 s in the background, 4.6 MB on the card |
| Scrolling the shelf | 10 ms a frame typically, 28 ms at worst; about 55 frames a second |
| A cover growing into its page | 26 to 29 ms a frame; the real page follows 0.5 to 0.6 s after the press |
| Memory | 68 MB at most while browsing |

The layouts were measured the same way with 1.0.0-rc.5, drawing to memory instead of the screen:

| | Typical frame while moving | Slowest one in twenty |
|---|---|---|
| Bookshelf | 15 to 18 ms | 20 to 36 ms |
| List | Up to 13 ms | 3 to 22 ms |
| Cover Flow | 17 to 21 ms | 27 to 28 ms |

The higher figures are with a direction held down, while covers are still loading. A cover takes 20 ms to get ready
for Cover Flow, in the background, and the first ones are there within a second of changing to it.

Starting was measured the same way with 1.0.0-rc.7, from when eManuAL is started and without the time the display
itself takes to open:

| | |
|---|---|
| The loading screen | 0.7 s. Before, nothing was drawn for 1.6 s |
| Covers on the shelf | 1.8 s |
| Longest pause of the spinner | 0.17 s |
| Turning a whole screen for reading upright | 6 ms, so a frame of scrolling takes 10 ms instead of 6 |

Two thirds of the time Pygame took to load, 0.65 s of 0.8, went on `pkg_resources`, which it only uses to find a font
that eManuAL does not need. `__main__.py` tells it to do without.

Eight of the 87 begin with a scan of the whole jacket opened out, back cover on the left and front on
the right. Two Game Boy Color covers are just as wide without being spreads. Since rc.5 the eight are cropped on
the shelf and the two are not.

**On a television** KNULLI's `knulli-resolution` script gives a program 1280 × 720 over HDMI, also when the television is
set to 1080p, so that is the most there is to draw with. Measured on the handheld off screen, on 30 December 2026, with
88 manuals. It has not been seen on a television yet:

| | 640 × 480 | 1280 × 720 |
|---|---|---|
| Drawing the shelf | 13 ms | 23 ms |
| Drawing a page | 7 ms | 12 ms |
| Preparing a square page | 138 to 157 ms, 480 pixels wide | 169 to 203 ms, 720 pixels wide |

On a computer, compared with rc.12 at 1280 × 720:

| | rc.12, enlarged | Now |
|---|---|---|
| Drawing the shelf | 3.2 ms | 1.8 ms |
| Cover Flow, moving | 3.7 ms | 2.9 ms |
| Preparing a page, fit width | 49 ms, 640 pixels wide | 96 ms, 1280 pixels wide |
| Covers in memory | 8 MB | 21 MB |

All 87 could be opened. Of the 12, 2 had words to search. `/tmp/emanual.log` records how long each page took.
SDL on the handheld has no `dummy` driver, so tests there have to draw to a plain surface.

## Screens

From `knulli-resolution`: the RG34XX and RG34XX SP are 720 × 480, the RG CubeXX is 720 × 720, and the other H700
handhelds are 640 × 480. The TrimUI Brick (1024 × 768) and Smart Pro (1280 × 720) sizes come from muOS's device list.
KNULLI's `es_input.cfg` has a button map for each of them.

## Checklist for the handheld

- [ ] On a television: covers are sharp, the picture fills the screen, and the shelf and Cover Flow move smoothly
- [ ] On a television: pages are ready before they are reached, scrolling at the steady speed

- [x] Covers appear quickly the first time, and at once after that
- [ ] The shelf and list scroll smoothly, Cover Flow turns smoothly, and a cover grows into its first page
      without stuttering
- [ ] Bookmark in the view options puts one in and takes it out, and L2 and R2 find it again from the page overview
- [ ] The loading screen appears promptly, and both spinners turn without catching
- [ ] Turned left and turned right are each the right way up, and up on the D-pad is up in both
- [ ] The ribbon is easy to see on the handheld's own screen
- [ ] Opens from Tools, and AL's box art appears afterwards
- [x] Scraped manuals are found
- [ ] Manuals scraped since the last restart are found too
- [ ] Scrolling is smooth in a scanned manual at fit width and at 200%
- [x] Pages are prepared quickly enough to keep up with scrolling
- [ ] L2 and R2 zoom, and holding any direction keeps scrolling
- [ ] The bookmark survives Menu + Start, and turning the handheld off
- [x] A 20-page scan is read in a reasonable time, and the interface stays smooth meanwhile
- [x] Searching Worms Armageddon for "grenade" finds the right pages
- [ ] Text is comfortable to read at arm's length, in all three papers

And on other handhelds, none of which we have:

- [ ] RG34XX, RG CubeXX, TrimUI Brick and TrimUI Smart Pro: the picture fills the screen, and the buttons do what the
      footer says
