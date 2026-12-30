# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Item icons on a 16 x 16 grid, one letter per pixel. The palette is memROMry's, with cream and red added."""

import pygame

SIZE = 16
COLOURS = {
    "o": (58, 32, 92), "k": (30, 18, 52), "w": (255, 250, 255),
    "p": (255, 140, 188), "P": (255, 205, 224), "d": (206, 78, 138),
    "l": (184, 156, 250), "L": (222, 206, 255), "v": (128, 98, 206),
    "m": (134, 226, 190), "M": (206, 252, 232), "g": (72, 160, 138),
    "y": (255, 218, 128), "Y": (255, 242, 200), "a": (222, 156, 74),
    "b": (128, 194, 255), "B": (210, 236, 255), "s": (76, 130, 206),
    "c": (255, 246, 222), "C": (232, 214, 182), "r": (232, 62, 88), "R": (255, 128, 140),
}
ICONS = {
    "systems": """
        ................ ................ ................ ..oooooooooooo.. .oLLLLLLLLLLLLo. oLlkkkkkkkkkklvo
        oLwkMmmmmmmmkpvo owwwmmmmmmmmkdpo olwkmmMMmmmmkpvo ollkmmmmmmmgklvo oLlkmmmmmmggklvo ollkkkkkkkkkklvo
        .ovvvvvvvvvvvvo. ..oooooooooooo.. ................ ................""",
    "options": """
        ................ ...oo.....oo.... ..oLvo...oLvo... ..oLvo...oLvo... ..oLvo..oPPpdo.. ..oLvo..oPpppdo.
        ..oLvo..opppddo. .oMMmgo..oddoo.. oMMmmmgooLvo.... ommmmmgooLvo.... .ommmgo.oLvo.... ..oggo..oLvo....
        ..oLvo..oLvo.... ..oLvo..oLvo.... ...oo....oo..... ................""",
    "cart": """
        ................ ..oooooooooooo.. .oLLLLLLLLLLLvo. .oLlvlvlvlvlvvo. .oLllllllllllvo. .oLookkkkkkoolo.
        .oLoPPppppppolo. .oLoPppppdppolo. .oLopppwwpppolo. .oLoppwwwwppolo. .oLodpppppddolo. .oLoooooooooolo.
        .oLllllllllllvo. ..ovllllllllvo.. ...oyayayayao... ...oooooooooo...""",
    "disc": """
        .....oooooo..... ...ooBBBLLLoo... ..oBBBBLLLLLLo.. .oBBBBBLLLLLPPo. .oBBBBLLLLLPPPo. oBBBBLoooooPPPpo
        oBBBLLowwwoPPppo obBLLLowkwoPpppo obLLLLowwwopppdo olLLLLooooopppdo .olLLLLPPPPppdo. .olllLPPPPpppdo.
        ..olllPPpppppo.. ...oollppppoo... .....oooooo..... ................""",
    "file": """
        ..ooooooooo..... ..owwwwwwwLoo... ..owwwwwwwLwLo.. ..owwwwwwwoooLo. ..owllllwwwwwLo. ..owwwwwwwwwwLo.
        ..owlllllllwwLo. ..owwwwwwwwwwLo. ..owllllllllwLo. ..owwwwwwwwwwLo. ..owllllllwwwLo. ..owwwwwwwwwwLo.
        ..owwwwwwwwwwLo. ..oLLLLLLLLLLLo. ..ooooooooooooo. ................""",
    "ideas": """
        .....oooooo..... ...ooYYYYyyoo... ..oYYYYyyyyyyo.. .oYYYyyyyyyyyao. .oYYyyayyayyyao. .oYyyyyaayyyyao.
        .oyyyyyaayyyyao. .oyyyyyaayyyaao. ..oyyyyaayyyao.. ...oyyyaayyao... ....oyyaayao.... ....oLLLLlvo....
        ....ovvvvvvo.... ....oLLLLlvo.... .....ovvvvo..... ......oooo......""",
    "manual": """
        ................ ..oooooooooooo.. .oBBBBBBBBBboco. .oBsbbbbbbbsoCo. .oBsbyyyyybsoco. .oBsbyYYYybsoCo.
        .oBsbyyyyybsoco. .oBsbbbbbbbsoCo. .oBsbBBBBBbsoco. .oBsbbbbbbbsoCo. .oBsbBBBbbbsoco. .oBsbbbbbbbsoCo.
        .obsssssssssoco. .ooooooooooooco. ..occcCcccCccco. ...oooooooooooo.""",
    "reading": """
        ................ ................ .oooooo..oooooo. occccccoocccccco ocllllcoocllcrro occccccooccccrro
        ocllllcoocllcrro occccccooccccrro ocllllcoocllcrro occccccooccccrro oclllccooclllrRo oCCCCCCooCCCCCCo
        obbbbbboobbbbbbo ossssssoosssssso .oooooooooooooo. ................""",
    "recent": """
        ................ ....oooooooo.... ..ooBBBBBBBBoo.. .oBBwwwwwwwwbbo. .oBwwwwowwwwwbo. oBwwwwwowwwwwwbo
        oBwwwwwowwwwwwbo oBwwwwwowwwwwwbo oBwwwwwooooowwbo oBwwwwwwwwwwwwbo oBwwwwwwwwwwwwbo obwwwwwwwwwwwwso
        .obwwwwwwwwwwso. .osbwwwwwwwwsso. ..oossssssssoo.. ....oooooooo....""",
    "search": """
        ....ooooo....... ..ooyyyyyoo..... .oyyBBBBByyo.... .oyBBwBBBByo.... oyBBwBBBBBbyo... oyBwBBBBBBbyo...
        oyBBBBBBBBbyo... oyBBBBBBBbbyo... oyBBBBBBbbbyo... .oyBBBBbbbyo.... .oyybbbbbyyoo... ..ooyyyyyoolvo..
        ....ooooo.ollvo. ...........ollvo ............ovvo .............oo.""",
    "speech": """
        ................ ..oooooooooooo.. .oBBBBBBBBBBBbo. oBbbbbbbbbbbbbso oBbbbbbbbbbbbbso oBbwwbbwwbbwwbso
        oBbwwbbwwbbwwbso oBbbbbbbbbbbbbso oBbbbbbbbbbbbbso .obssssssssssso. ..ooosbbsooooo.. ....obbso.......
        ....obso........ ....oso......... ....oo.......... ................""",
    "paper": """
        ..oooooooooooo.. ..occcccovvvvo.. ..oclllcovlllo.. ..occcccovvvvo.. ..oclllcovlllo.. ..occcccovvvvo..
        ..oclllcovlllo.. ..occcccovvvvo.. ..oclllcovlllo.. ..occcccovvvvo.. ..oclllcovlllo.. ..occcccovvvvo..
        ..ocllccovllvo.. ..occcccovvvvo.. ..oooooooooooo.. ................""",
    "speed": """
        ................ .oo..........oo. .omo........omo. .ommo......ommo. ..ommo....ommo.. ...ommo..ommo...
        ....ommoommo.... .....ommmmo..... .oo...ommo...oo. .ogo...oo...ogo. .oggo......oggo. ..oggo....oggo..
        ...oggo..oggo... ....oggooggo.... .....oggggo..... ......oooo......""",
    "view": """
        ................ ...oooooooooo... ...occcccccco... ...ocllllllco... ...occcccccco... ..oocllllllcoo..
        .oboccccccccobo. obbbbbbbbbbbbbbo .oboccccccccobo. ..oocllllcccoo.. ...occcccccco... ...ocllllllco...
        ...occcccccco... ...oooooooooo... ................ ................""",
    "glasses": """
        ................ ................ ................ ................ .oooooo..oooooo. oyyyyyyooyyyyyyo
        oyBBwByooyBBwByo oyBBBwyyyyBBBwyo oyBBBByooyBBBByo oyBBBByooyBBBByo oyyyyyyooyyyyyyo .oooooo..oooooo.
        ................ ................ ................ ................""",
    # The mark on a cover. It is also drawn at half this size, so it is kept simple.
    "turn": """
        ................ .ooooooooooooo.. oLLLLLLLLLLLLLo. oLkkkkkkkkkkkLo. oLkkkkkooooooooo oLkkkkkoBBBBBBso
        oLkkkkkoBkkkkbso oLLLLLLoBkkkkbso .oooooooBkkkkbso ..oyo..oBkkkkbso ..oyo..oBkkkkbso ..oyyoyoBbbbbbso
        ...oyyyoBbyybbso ....ooooBbbbbbso .......osssssso. ........oooooo..""",
    "bookmark": """
        ...oooooooooo... ...oRRRRRRRRo... ...oRrrrrrrro... ...oRrrrrrrro... ...oRrrrrrrro... ...oRrrrrrrro...
        ...oRrrrrrrro... ...oRrrrrrrro... ...oRrrrrrrro... ...oRrrrrrrro... ...oRrrrrrrro... ...oRrrooRrro...
        ...oRroooorro... ...oroo..ooro... ...ooo....ooo... ................""",
    "motion": """
        ................ .......ooooooooo .......oBBBBBBco ooooo..oBbbbbbCo olllo..oByyyybco ooooo..oBywywbCo
        .......oByyyybco ooooooooBbbbbbCo oLLLLLoobkkkkbco ooooooooBbbbbbCo .......ossssssso ooooo..ooooooooo
        olllo...oao.oao. ooooo..oao...oao .......oo.....oo ................""",
    "dice": """
        ................ ................ ....ooooooooooo. ...oLLLLLLLLLLoo ..oLLLLLLLLLLovo .ooooooooooooovo
        .owwwwwwwwwwovvo .owkkwwwwkkwovko .owkkwwwwkkwovvo .owwwwkkwwwwokvo .owwwwkkwwwwovvo .owkkwwwwkkwovo.
        .owkkwwwwkkwoo.. .owwwwwwwwwwo... .oooooooooooo... ................""",
    "layout": """
        ................ .oooooo..oooooo. .oBBBBo..oLLLLo. .oBbbso..oLllvo. .oBbbso..oLllvo. .oBbbso..oLllvo.
        .osssso..ovvvvo. .oooooo..oooooo. .oooooo..oooooo. .oMMMMo..oRRRRo. .oMmmgo..oRrrdo. .oMmmgo..oRrrdo.
        .oMmmgo..oRrrdo. .oggggo..oddddo. .oooooo..oooooo. ................""",
    "shelf": """
        ................ .oooo........... .oBboooo........ .oBbopPooooo.... .oybopPoMmmoooo. .oybopPoMmmoyao.
        .oBbopPoMmmoyao. .oBbopPoMmmoyao. .oBbopPoMmmoyao. .oBbopPoMmmoyao. .oBbopPoMmmoyao. .oBbopPoMmmoyao.
        .oBbopPoMmmoyao. oooooooooooooooo olllllllllllllvo oooooooooooooooo""",
}
# Two more are the booklet with a badge on it: (recoloured, badge, left, top)
BADGED = {
    "finished": ({}, ".......oo ......omo oo...ommo omo.ommo. ommommo.. .ommmo... ..omo.... ...o.....", 7, 8),
    "missing": ({"b": "v", "B": "l", "s": "o", "y": "v", "Y": "l", "c": "L", "C": "v"},
                ".ooooo. oyyyyyo oyoooyo ooo.oyo ..ooyo. ..oyo.. ..ooo.. ..oyo.. ..ooo..", 7, 7),
}
NAMES = (*ICONS, *BADGED)


def draw(name: str) -> pygame.Surface:
    part = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    swap, badge, left, top = BADGED.get(name, ({}, "", 0, 0))
    rows = ICONS["manual" if name in BADGED else name].split()
    assert len(rows) == SIZE and all(len(row) == SIZE for row in rows), \
        (name, len(rows), [(i, len(r)) for i, r in enumerate(rows) if len(r) != SIZE])
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != ".":
                part.set_at((x, y), COLOURS[swap.get(key, key)])
    for y, row in enumerate(badge.split()):
        for x, key in enumerate(row):
            if key != ".":
                part.set_at((left + x, top + y), COLOURS[key])
    return part
