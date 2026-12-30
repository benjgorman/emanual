# Guide

## The collection

These are always written at the bottom of the screen.

| Button | Action |
|---|---|
| D-pad or left stick | Look around |
| A | Open the manual |
| B | Exit. From one system or a search, back to the whole collection first |
| X | Search by title |
| Select | View options: layout, order, ribbons, and letting AL choose |
| Y | Settings. Start does the same |
| L1 / R1 | Change which manuals are shown: everything, recently read, or one system |
| L2 / R2 | Move along the ones that are shown: to the previous or next letter |

eManuAL opens at the last manual you were reading, so **A** carries on. In a search, **A** types, **X** deletes, **Y** is
a space and **Start** shows the results.

### Layouts

**Select** opens the view options, which change how the collection looks. eManuAL remembers them.

| Layout | |
|---|---|
| Bookshelf | Shelves of covers. More fit on a television |
| List | Small covers with titles and systems. Left and right move a screenful |
| Cover Flow | One large cover, with its neighbours angled away on either side |

| Order | |
|---|---|
| A to Z | By title, whatever the system |
| By system | L1 and R1 go from one system to the next. On the bookshelf, each one starts a new shelf |
| Recently read first | Then the rest, A to Z |
| Newest first | By when each manual arrived on the card |

In the last two, L2 and R2 skip a few manuals at a time, because letters would mean nothing.

Two more things are here. **Games without manuals** leaves a gap for each one, if you would like to know what is
missing. **Let AL choose one** does what it says, and he prefers something you haven't opened.

### Ribbons

A red ribbon in a cover means there is a page to go back to: you are part of the way through, or you put a
bookmark in it. Under the chosen cover it says which, such as *Page 9* or
*2 bookmarks*. The list also says which manuals you have opened or read. To hide the ribbons, press **Select** and
change **Ribbons on covers**.

To mark a manual as read or unread yourself, press **Y** and change **This manual**.

### Covers


The first time you open eManuAL, AL makes a small copy of every cover, starting with the ones in front of you. They
are kept, so after that they are there straight away.

Some booklets were scanned opened out, with the back and front covers in one wide picture. Only the front
is shown on the shelf. The manual itself is never changed, and opens with the whole picture.

## Reading

| Button | Action |
|---|---|
| D-pad or left stick | Scroll, and move sideways when zoomed. Hold to keep going |
| L1 / R1 | Previous or next page |
| L2 / R2 | Zoom out or in |
| A | Change view: fit width, whole page, close up |
| X | Search the words in this manual |
| Y | See every page, and jump to one |
| Select | View options: how you are holding the handheld, paper, scrolling speed, go to a page, bookmark |
| Start | Show what every button does. Press it again to hide them |
| B | Put it back. Your place is kept |
| Menu + Start | Exit |

The buttons are shown when a manual opens, and leave as soon as you start reading. The page number shows for
a moment when you turn a page. In whole-page view the D-pad turns pages.

To put a bookmark in a page, press **Select** and choose **Bookmark**. It is the last one, so **Up** goes straight to
it. The same takes it out again.

Under **Y**, the page you are on says *here* and red ribbons mark your bookmarks. **L2** and **R2** go from one
bookmark to the next.

### Holding it upright

Most manuals are taller than they are wide, so a whole page fits better with the handheld on its side. Press
**Select** and change **Handheld** to *Turned left* or *Turned right*, whichever way you like to hold it. Up on the
D-pad is still up, and the page overview, search and options turn with it. The collection stays level. eManuAL
remembers how you hold it until you change it back to *Level*.

**Paper** can be original, warm or dim, for reading at night. It changes only what is on screen.

## Settings

Press **Y** at the collection.

| Setting | |
|---|---|
| This manual | Unread, part read or read |
| Animation | Reduced keeps AL still, and goes straight to pages and covers. Spinners turn more slowly |
| AL | Hidden takes him off every screen |
| AL's comments | Off keeps him, but quiet |
| Forget what I've read | Clears every place that was kept. Your bookmarks stay |

## Getting manuals

eManuAL reads what is already on the card. To have KNULLI download manuals, open its main menu with
**Start**, then **Scraper**. Choose **ScreenScraper**, turn on **Manual** in the scraper settings,
and scrape. ScreenScraper needs a free account.

You can also add your own: put a PDF in `roms/<system>/manuals`, with the same name as the game.
`Tetris (World).gb` goes with `Tetris (World).pdf` or `Tetris (World)-manual.pdf`.

Then open eManuAL again. It looks at the card every time it starts.

## Searching a scan

Most retro manuals are scans, so their pages are photographs of words. When you have had one open for ten
seconds, AL quietly starts reading it too, so that the words are ready when you press **X**. That takes about five
seconds a page, so two minutes for a typical manual. If you search before he has finished, you don't have to wait:

- Type your word straight away. Matches appear as he comes to them.
- Pick a match and carry on reading. He continues in the background while the manual is open.
- Close the manual whenever you like. He keeps what he has read, and carries on from there next time.

Each page is only ever read once, and only in manuals that you open. Manuals with real text need next to no
reading, so they can be searched at once.

AL reads printed English well. He may miss ornate lettering, handwriting and words in other alphabets, so
if a word isn't found, try another or look through the page overview (**Y**).

## What it saves

One folder, `system/configs/emanual`, with your options, your places and bookmarks, a small copy of each cover, and
the words of the manuals you have opened or searched. A cover takes about 50 KB, and goes when its manual
does. The words of a whole manual take about as much, and are read again only if its file changes.

When you open it, it also asks KNULLI's menu to show AL's box art beside eManuAL in Tools. That
changes only eManuAL's own entry, and keeps any picture you have chosen yourself.

## If something goes wrong

- **"This manual can't be opened"** means the file is damaged, locked or not really a PDF. Scrape it
  again, or replace it.
- **A page is slow to sharpen.** Very large scans take the handheld a moment. The page is shown
  softly first where possible, and sharpens by itself.
- **"No words to search"** in a manual that clearly has some means the program that reads scans is
  missing or damaged. Copy the `eManuAL` folder to the card again.
- The log of the last run is in `/tmp/emanual.log` until the handheld is turned off.

## Removing it

Delete `eManuAL.sh`, the `eManuAL` folder and `images/eManuAL-*.png` from `roms/tools`, and
`system/configs/emanual`.
