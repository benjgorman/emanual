# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""An alphabet of strokes. One set of letters, drawn thick, thin, slanted, round or square, makes every logo and heading."""
A = {
"A": (4, "M0 6V1.2L1.2 0H2.8L4 1.2V6M0 3.8H4"), "B": (4, "M0 0H3L4 .9V2.1L3.2 2.9L4 3.7V5.1L3 6H0ZM0 2.9H3.2"),
"C": (4, "M4 1.3V1.2L2.8 0H1.2L0 1.2V4.8L1.2 6H2.8L4 4.8V4.7"), "D": (4, "M0 0H2.8L4 1.2V4.8L2.8 6H0Z"),
"E": (3.6, "M3.6 0H0V6H3.6M0 3H3"), "F": (3.6, "M3.6 0H0V6M0 3.1H3"), "G": (4, "M4 1.3V1.2L2.8 0H1.2L0 1.2V4.8L1.2 6H4V3.2H2.4"),
"H": (4, "M0 0V6M4 0V6M0 3H4"), "I": (0, "M0 0V6"), "J": (3.4, "M3.4 0V4.8L2.2 6H1.2L0 4.8V4.2"),
"K": (4, "M0 0V6M4 0L.8 3L4 6M0 3H.8"), "L": (3.4, "M0 0V6H3.4"), "M": (5, "M0 6V0L2.5 3.2L5 0V6"), "N": (4, "M0 6V0L4 6V0"),
"O": (4, "M1.2 0H2.8L4 1.2V4.8L2.8 6H1.2L0 4.8V1.2Z"), "P": (4, "M0 6V0H2.8L4 1.1V2.6L2.8 3.7H0"),
"Q": (4, "M1.2 0H2.8L4 1.2V4.8L2.8 6H1.2L0 4.8V1.2ZM2.4 4.2L4 6"), "R": (4, "M0 6V0H2.8L4 1.1V2.4L2.8 3.5H0M2.2 3.5L4 6"),
"S": (4, "M4 1.2L2.8 0H1.1L0 1V2.1L.9 3H3.1L4 3.9V5L2.9 6H1.2L0 4.8"), "T": (4, "M0 0H4M2 0V6"),
"U": (4, "M0 0V4.8L1.2 6H2.8L4 4.8V0"), "V": (4.4, "M0 0L2.2 6L4.4 0"), "W": (5.6, "M0 0L1.3 6L2.8 1.6L4.3 6L5.6 0"),
"X": (4.2, "M0 0L4.2 6M4.2 0L0 6"), "Y": (4.2, "M0 0L2.1 3L4.2 0M2.1 3V6"), "Z": (4, "M0 0H4L0 6H4"),
"0": (3.6, "M1.1 0H2.5L3.6 1.1V4.9L2.5 6H1.1L0 4.9V1.1Z"), "1": (1.2, "M0 1L1.2 0V6"), "2": (3.6, "M0 1.1L1.1 0H2.5L3.6 1.1V2.3L0 6H3.6"),
"3": (3.6, "M0 0H3.6L1.8 2.4H2.5L3.6 3.5V4.9L2.5 6H1.1L0 4.9"), "4": (3.8, "M2.9 6V0L0 4.3H3.8"), "5": (3.6, "M3.6 0H0V2.5H2.5L3.6 3.6V4.9L2.5 6H0"),
"6": (3.6, "M3 0H1.4L0 1.6V4.9L1.1 6H2.5L3.6 4.9V3.6L2.5 2.6H0"), "7": (3.6, "M0 0H3.6L1.4 6"), "8": (3.6, "M1.1 0H2.5L3.4 .9V2L2.6 2.8H1L.2 2V.9ZM1 2.8L0 3.8V4.9L1.1 6H2.5L3.6 4.9V3.8L2.6 2.8"),
"9": (3.6, "M.6 6H2.2L3.6 4.4V1.1L2.5 0H1.1L0 1.1V2.4L1.1 3.4H3.6"), "&": (4.4, "M4.4 6L1 2V.9L1.8 0H2.6L3.3 .8V1.7L0 4V5L1 6H2.6L4.4 3.7"),
"!": (0, "M0 0V3.9M0 5.8V6"), "'": (0, "M0 0V1.1"), "-": (2, "M0 3H2"), ".": (0, "M0 5.9V6"), ",": (.4, "M.4 5.8L0 7"), "?": (3.4, "M0 1.1L1.1 0H2.3L3.4 1.1V2.2L1.7 3.4V4M1.7 5.8V6"), ":": (0, "M0 1.6V1.7M0 5V5.1"), "/": (3, "M0 6L3 0"), " ": (1.6, ""),
}
KERN = {"FT": .7, "LT": .6, "AT": .5, "TA": .8, "AV": .7, "VA": .7, "AY": .7, "LY": .6, "RT": .2, "TO": .3, "FO": .4, "KE": .1, "AW": .6, "WA": .6}
def line(text, gap):
    """Every letter of a line with its place, and the whole width, for strokes `gap` apart from middle to middle."""
    x, out = 0, []
    for c in text.upper():
        w, d = A[c]; x -= KERN.get((out[-1][0] if out else "") + c, 0); out.append((c, x, w, d)); x += w + gap
    return out, x - gap
def block(text, high, weight=1.25, space=.55, skew=0, join="miter", cap="butt", fill="#fff", coats=(), extra="", dance=None, squash=1, defs="", cut=None):
    """A line of lettering `high` pixels tall. `coats` are (extra width, colour, dx, dy) drawn underneath, furthest first."""
    import math
    letters, wide = line(text, weight + space); k = high / (6 + weight); pad = weight / 2 + max([c[0] / 2 + abs(c[2]) for c in coats] or [0]) + .1
    lean = math.tan(math.radians(skew)); g = ""
    for n, (c, x, w, d) in enumerate(letters):
        turn = f' rotate({dance[n % len(dance)][0]} {w/2} 3) translate(0 {dance[n % len(dance)][1]})' if dance else ""
        g += f'<path d="{d}" transform="translate({x:.2f} 0){turn}"/>'
    W, H = wide + 2 * pad + 6 * lean, 6 + 2 * pad
    style = f'fill="none" stroke-linejoin="{join}" stroke-linecap="{cap}" stroke-miterlimit="3"'
    under = "".join(f'<g {style} stroke="{colour}" stroke-width="{weight + grow}" transform="translate({dx} {dy})">{g}</g>' for grow, colour, dx, dy in coats)
    return (f'<svg class="block" role="img" aria-label="{text}" width="{W * k * squash:.1f}" height="{H * k:.1f}" viewBox="0 0 {W:.2f} {H:.2f}" preserveAspectRatio="none" {extra}><defs>{defs}</defs>'
            f'<g transform="translate({pad + 6 * lean:.2f} {pad}) skewX({-skew})">{under}<g {style} stroke="{fill}" stroke-width="{weight}">{g}</g>{f'<path d="M{-weight/2-.3} 2.98H{wide+weight/2+.3}" stroke="{cut}" stroke-width=".3"/>' if cut else ""}</g></svg>')
def gradient(name, *stops, low=6.6, high=-.6):
    return f'<linearGradient id="{name}" gradientUnits="userSpaceOnUse" x1="0" y1="{high}" x2="0" y2="{low}">' + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>"
