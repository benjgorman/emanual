# Contributing

Bug reports, ideas, fixes and other firmware are all welcome. [AGENTS.md](AGENTS.md) describes the code,
the commands and what is out of scope.

## Sending a change

- Open an issue first for anything large, so that nobody's time is wasted.
- Run the tests, and look at the result of `dev/screenshots.py` if you changed a screen.
- Your change must be your own work, or something you have the right to share.

You keep the copyright in what you send. By sending it, you agree to share it under the same licence as the
rest of the code: GPL-3.0-only, with the additional permission and terms in [NOTICE](NOTICE). There is
nothing to sign.

## AL

AL, his lines, the logo and the box art are not under the GPL. They have
[a licence of their own](emanual/character/LICENSE.txt), because Benjamin Gorman would like to be able to
use AL elsewhere one day. That covers everything in `emanual/character` and `images`.

Suggestions for AL are welcome in an issue. Please don't send new drawings or lines as a pull request
unless you have agreed it with Benjamin first, in writing, because it has to be clear who holds the rights.

## Sideways Sid and Iron Meridian

These two pretend manuals, in `dev/manuals/reserved`, have
[their own licence](dev/manuals/reserved/LICENSE.txt) too, in case they become real games one day. The same
goes for them: ideas are welcome in an issue, but please agree any drawings or words with Benjamin first, in
writing. Oversteer and the NOVADISC 32 are under the GPL, so go ahead.

## Sharing a changed eManuAL

Go ahead. AL can stay if it is still an app for reading game manuals, you say clearly that you have
changed it, and he is left as he is. So can the two manuals, unchanged. Share your source, and keep the credits in [NOTICE](NOTICE).

## Making something else from it

The code is yours to build on, but AL, the logo and two of the pretend manuals have to stay behind:

1. Delete `emanual/character`, `images`, `dev/manuals/reserved` and `docs/screenshots`.
2. Change `NAME` and `HOME_PAGE` in `emanual/__init__.py`, and the name wherever else it appears.
3. Keep `NOTICE`, and add that your version comes without AL.
4. Run `dev/screenshots.py` for new pictures. The first one is also used in the handheld's menu.

Nothing else is needed. The app notices that he isn't there, shows its name in plain lettering and leaves
out his options. If you would like somebody of your own to look after the place, `bake` in
[dev/art/parts.py](dev/art/parts.py) makes the picture files, and `lines.json` holds what is said and when.
