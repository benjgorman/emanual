# Design notes

eManuAL and memROMry should look as if they were designed together. The shared rules (backdrop, panels,
type, contrast, selection, words) are in
[memROMry's design notes](https://github.com/benjgorman/memromry/blob/main/docs/DESIGN.md) and apply
here unchanged. This page covers what is different.

## The collection

The original manuals are beautiful pieces of graphic design, and they are what this is for. Everything
else gives them room.

- **The collection is the only way in.** There is no menu before it, and one press opens what you are
  looking at.
- **Three layouts, one collection.** The bookcase, two shelves of four, is what it opens with. The list is for
  finding a name. Cover Flow is for enjoying the covers. Every button does the same in all three, and changing
  layout stays at the same manual.
- **Covers are never tinted or written on.** They come from the first page, not from box art. Whatever its
  shape, each takes up about the same area, as real booklets do.
- **Only a folded-out cover is cropped**, and only its copy on the shelf. See below.
- **The chosen one** has a soft blue glow. Its title and system go underneath, like the card beside a picture.
- **The buttons are always written down.** The main ones are along the bottom, all in the same style, and never
  take turns. Search, View options and Settings are against the right-hand side, so they stay exactly where they
  are when a drawer opens and A and B change their meaning.
- **View options and Settings.** How the collection looks is behind Select. Everything else is behind Y.
- **The shoulder buttons** are on either side of the title. L1 and R1 change what is on show. L2 and R2 move along
  it.
- **View options** take effect behind the drawer as each choice is made. By system, every system starts a new shelf
  of the bookcase, and its name is where eManuAL's usually is.
- **A is red and B is yellow**, as they are on the handheld. The letters are always there too. The other buttons are
  lavender, as every button is in memROMry.
- **The wall and the sky.** Behind the bookcase it is dark and nearly plain, so that the covers stand out. Everywhere
  else the sky is a deeper blue and purple than memROMry's, with stars at three distances. There are only faint ones
  behind words.
- **Starting.** AL reads and a spinner turns until the covers are in place. The window opens before most of eManuAL has
  been loaded, so there is something to look at as early as possible. It never waits longer than it has to.
- **Opening.** The cover grows from its place on the shelf to fill the screen, with a spinner over it until the real
  page is there. A large cover looks so much like a page that nothing else would say it isn't one yet.
- **Accent.** Soft blue, `#92ceff`, wherever memROMry uses pink.

![The shelf](screenshots/shelf.png)

### The ribbon

A red ribbon sticks out of the top of a cover when there is a page to go back to: a place that was kept, or a bookmark
somebody put in. It is behind the cover, so it hides none of it, and the words under the chosen manual say which it is.

There were three different marks in rc.5 and rc.6, with a tick for opened and a yellow slip for a kept place. They told
people more than they wanted to know, and got between them and the covers.

### Folded-out covers

Some first pages are the back and front of a booklet side by side. `fold.py` shows the right-hand part when the
cover is wide, half of it would be a sensible shape for a booklet, and one of these is also true:

- a fold runs from top to bottom through the middle, stronger than nearly any other line in the picture;
- half of it is the usual shape for that system, going by at least three other manuals;
- it is nearly twice as wide as it is tall, which no single page is.

Otherwise it is left whole. On a real card with 87 manuals, this found all eight folded-out covers and left both
Game Boy Color booklets, which really are wide, alone.

## Reading

- The pages form one long strip with a 6 pixel gap. Every page is as wide as the screen at 100%,
  whatever its real size, so a folded map does not make the text next to it tiny.
- One press moves 56 pixels. Holding scrolls at a steady pace that picks up after about a second.
- Movement eases towards a target in the same way for scrolling, turning and jumping. Reduced motion
  goes straight there.
- Zooming keeps the middle of the screen where it was. A look at the whole page comes back to the
  same words.
- A page that is not ready is shown from the nearest size there is, then sharpens. Only a page nobody
  has seen yet is ever blank.
- A manual is finished when its last page has been reached. Opening it again starts at the front.
- The buttons and AL are there when a manual opens, and leave when the page moves or after three seconds. After
  that, only an answer to a button is drawn over the page, and never for long: a page number, how far it is zoomed,
  a bookmark. Start brings back the buttons, all of them this time, until it is pressed again or the page moves.
- **X is Search and Select is View options**, here as well as at the collection. Looking something up is what most
  people open a manual for, so it always has a button of its own. A bookmark is the last of the view options.

### Held upright

A page is usually taller than it is wide, so turning the handheld shows nearly twice as much of it. Everything that
opens over a page is laid out again for 480 by 640: the header, the footer and AL's bubble each have room for two lines,
and the overview has four pages across instead of five. The D-pad turns with the picture. Only reading turns, because
the collection is made of rows.

## Other screens

Everything is measured as if the screen were at least 640 by 480, and drawn with all the pixels there really are.
`ui.enlargement` says how many of those there are to one of ours. It goes up in halves, because the drawings are made
of squares of two pixels: at one and a half they become three, and stay sharp.

| Screen | Measured as | Pixels to one of ours | On the bookshelf |
|---|---|---|---|
| 640 × 480 | 640 × 480 | 1 | 2 shelves of 4 |
| 720 × 480 | 720 × 480 | 1 | 2 shelves of 5 |
| 720 × 720 | 720 × 720 | 1 | 3 shelves of 4, a little larger |
| 1024 × 768 | 683 × 512 | 1.5 | 2 shelves of 4, a little larger |
| 1280 × 720, and any handheld on a television | 853 × 480 | 1.5 | 2 shelves of 6 |

- **Covers are never enlarged.** Each is made at the size it is shown, from the copy on the card, which is larger than
  any of these screens needs. Pages are drawn by Poppler at the width of the screen.
- **A few more covers, not as many as would fit.** Six on a row keeps tall covers as big on a television as four did,
  with less room between them. Square ones are a tenth smaller.
- A taller screen has more rows, and larger covers in Cover Flow. AL and his bubble stay together in the middle.

| 1280 × 720 | 720 × 720 |
|---|---|
| ![The shelf on a television](screenshots/shelf-1280x720.png) | ![The shelf on a square screen](screenshots/shelf-720x720.png) |

## Searching a scan

There is no separate step for reading a scan, nothing to set up and nothing to manage. AL starts by himself when a
manual has been open for ten seconds, which is longer than a glance, and says nothing about it. Search looks the
same as in any other manual, except that the results arrive as he reads if he hasn't finished.

- The keyboard opens at once, because typing takes about as long as the first few pages.
- **Start** works before there is a match. AL then has the screen to himself until the first one arrives.
- Matches are listed in page order, so new ones appear below and the cursor stays where it was.
- Leaving a search doesn't stop him, because the next one will need the words too. Closing the manual does.
- How far he has got is always written in words, with a thin line beside it.

![Waiting for the first match](screenshots/scan-waiting.png)

## AL

AL is the custodian of the collection. In full he is eManuAL, like the app, but only the title says so: everywhere
else he is AL, always in capitals, because *Al* looks like *AI* in the reading font. He is quietly proud of the manuals in his care and delighted when
someone takes an interest. He helps find things, makes the occasional dry remark, then steps aside.

He is a tiny blue hardback with cream pages, oversized reading glasses, thin arms, brown shoes and a red
ribbon. He shares ROM's grid, outline and shading. He, the logo and the box art have
[a licence of their own](../emanual/character/LICENSE.txt), and the scripts that draw them are not published.

![AL's moves](screenshots/al.png)

| When | AL |
|---|---|
| Nothing much | Adjusts his glasses |
| Looking for something | Flicks through his own pages |
| Found it | A smug little smile |
| No results | Looks over his glasses |
| Something to read | Reads an even smaller book |
| Zooming in | Produces a magnifying glass |
| Reading a scan for a search | Follows each line with the magnifying glass, turns the page, rests his eyes |
| A manual goes back on the shelf | Can't help a little hop |
| No manual | Takes it personally |
| A minute without a button | Closes himself, and leaves his glasses on top |

He is well read, quietly sarcastic and slightly pedantic, and he is on the reader's side. The jokes
are about manuals, books and himself, never about how anyone plays.

- He sits on top of the bookcase, small, and only speaks now and then: on arrival, at a new shelf, when a
  manual goes back, or when somebody lingers over a cover. A remark goes away by itself, and he never
  repeats one until he has used them all.
- The name of the shelf always stays on show. If there is no room beside it, he finds something shorter
  to say, or says nothing.
- **He leaves the page alone while someone is reading.** He is there when a manual opens, when a button gives him
  something to do, and at the end.
- He can be quiet, or away altogether, and those are separate choices. When he is away, nothing is left where he
  would have been.
- He never carries information that is not also written elsewhere, so his comments can be turned off.
