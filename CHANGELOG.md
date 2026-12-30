# Changelog

## 1.0.0 (30 December 2026)

First full release.

- **Sharp on a television.** Covers, pages, words and AL are drawn with every pixel of a 720p picture, instead of being
  drawn for the handheld's screen and enlarged. It fills a widescreen too, with six covers on a shelf instead of four.
- It also fills the screens of the other handhelds KNULLI supports: 720 × 480, 720 × 720, 1024 × 768 and 1280 × 720.
- Nothing looks different on a 640 × 480 screen. The other sizes have been drawn on a computer, and 1280 × 720 on an
  RG35XX H, but none has been seen on a television or on those handhelds yet.

## 1.0.0-rc.12 (30 December 2026)

The first version to be published. It looks and works as rc.11 did.

- **AL has [a licence of his own](emanual/character/LICENSE.txt).** The code is still GPL-3.0. AL, his lines, the logo
  and the box art can be shared freely as part of eManuAL, and need permission for anything else.
- eManuAL runs without AL's files, so that a project built from it can leave him out. [CONTRIBUTING.md](CONTRIBUTING.md)
  says how.
- *About eManuAL* explains both licences.

## 1.0.0-rc.11 (30 December 2026)

- **ManuAL is now eManuAL.** So is AL, in full, but he still goes by AL.
- The name is new everywhere: `eManuAL.sh` and the `eManuAL` folder in `roms/tools`, the pictures beside them, and
  `system/configs/emanual` for what it saves. Nothing before this was released, so it doesn't look for the old folder.
  To keep your places from an earlier candidate, rename `system/configs/manual` to `emanual`.

## 1.0.0-rc.10 (30 December 2026)

- **Scans are ready to search sooner.** AL starts reading one by himself when it has been open for ten seconds, instead
  of waiting for the first search. He says nothing about it, stops when the manual is closed, and carries on from the
  same page next time. He never reads a manual that you haven't opened.
- B on the search keyboard is always *Back*, and no longer stops him.

## 1.0.0-rc.9 (30 December 2026)

- **X searches the manual** again while reading, as it searches titles at the collection. It works from the page, the
  view options and the page overview.
- Bookmarks are in the view options instead. **Select**, **Up**, **A** puts one in, or takes it out.

## 1.0.0-rc.8 (30 December 2026)

The buttons while reading:

- **X** puts a bookmark in the page, or takes it out. It does the same in the page overview.
- **Select** opens the view options, as it does at the collection. Searching a manual is in there now, at the end.
- **Start** shows what every button does, until it is pressed again or the page moves.

## 1.0.0-rc.7 (30 December 2026)

- **A loading screen** while ManuAL starts, up in under a second instead of nearly two.
- **A spinner** over the cover until the real page is there. With reduced motion there was nothing at all to say that a
  manual was still opening.
- **Read upright.** Turn the handheld to the left or right and the page, options, search and overview turn too. It is
  under Start while reading.
- **The shelf looks as it did in rc.4**: larger covers, a plain dark wall, and one red ribbon for a page to go back to.
  The ticks and yellow slips are gone. One setting hides the ribbons, instead of one for each mark.
- The A button is red and the B button is yellow.
- Letting AL choose a manual has moved to View options.

## 1.0.0-rc.6 (30 December 2026)

- Select is now **View options** and Y is **Settings**. Select is to the left of Y.
- The buttons along the bottom stay where they are when either one opens. Search has the same style as the rest.
- The shoulder buttons say what they do: L1 and R1 change shelf, and L2 and R2 go to the next letter, or skip a few.
- Select also closes the list of marks, because that is part of View options.

## 1.0.0-rc.5 (30 December 2026)

Refinements after using rc.4 and rc.1 side by side on the handheld.

- **Reading is as it was in rc.1.** The buttons show when a manual opens, then a page number when it turns. The
  larger options and page overview are back, and so is AL. Searching scans and every later fix are kept.
- **Three layouts**: the bookshelf, a compact list, and Cover Flow. Select changes between them.
- **Three different marks.** A green tick for opened, a yellow slip for a place that was kept, and a red ribbon
  only for bookmarks. Each can be hidden.
- **Bookmarks of your own.** Select puts one in the page you are reading. L2 and R2 go between them in the page
  overview.
- Booklets that were scanned opened out show only their front cover on the shelf. The manual is not changed.
- The main buttons are always written at the bottom of the collection, with Search picked out, and the shoulder
  buttons are beside the title.
- AL can be hidden altogether, or only kept quiet. A manual can be marked as read or unread by hand.
- Animation has an icon that looks like movement.
- A deeper blue and purple sky, with brighter stars. Screens are also quicker to draw.
- Places kept by earlier versions carry over.

## 1.0.0-rc.4 (29 December 2026)

The shelf can be arranged, and its buttons make more sense.

- **Select** arranges the shelf: A to Z, by system, recently read first, or newest first. By system, each
  one starts a new shelf, and L1 and R1 go from one to the next. The choice is remembered.
- **Y** opens the options that were behind Start. Start still opens them too.
- Letting AL choose is now the first of the options, instead of having a button that seemed to jump about.
- Showing games without manuals has moved in with the arrangement.
- L2 and R2 skip a screenful when the shelf is not in order of title.

## 1.0.0-rc.3 (29 December 2026)

Scanned manuals can be searched.

- The first search of a scan has AL read it, one page at a time, entirely on the handheld. Matches appear
  as he finds them, and you can go to one while he carries on. A page takes about five seconds.
- Stopping keeps every page read so far. Each page is read once and remembered until its PDF changes.
- Manuals with real text are still searched directly. If only some pages are pictures, only those are read.
- The download is larger, 5 MB instead of 1 MB, because it includes Tesseract and its English model.

## 1.0.0-rc.2 (29 December 2026)

The manuals are the stars of the show. AL simply looks after them.

- Opens at a bookcase of real covers, taken from the first page of each manual and kept for next time.
  The first screen, the lists and the statistics are gone.
- One press opens a manual. Its cover grows off the shelf until it is the first page.
- Nothing at all is drawn over a page while reading.
- L1 and R1 change shelf: everything, recently read, or one system. Y lets AL choose.
- Settings are in one short drawer behind Start, with the other buttons written underneath.
- AL is now the custodian of the collection: smaller, quieter, prouder.
- The page overview shows fewer, larger pages.

## 1.0.0-rc.1 (29 December 2026)

First version. Its speed was measured on an RG35XX H, but the screen and buttons are still to be tried
by hand: the checklist is in [docs/PLATFORM.md](docs/PLATFORM.md).

- Finds the manuals KNULLI has scraped, and any PDF you add yourself, with their games and box art.
- A continuous reader: smooth scrolling, fit width, whole page and zoom to 400%, page overview, go to
  page, and three kinds of paper.
- Remembers the page, zoom and exact position in every manual.
- Search by game title, and by the words inside manuals that have real text.
- Meet AL, the resident librarian.
- Never changes a manual, and has no network use.
