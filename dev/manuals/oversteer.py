# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""A driving game that never was."""
import math
from hud import *
from kit import *
from scan import scan
RED, NIGHT, GOLD = "#d4161c", "#141826", "#ffc21a"
CHROMEY = gradient("ch", (0, "#fff"), (.42, "#dfe6f2"), (.5, "#5a6a8c"), (.56, "#8f9fc0"), (.8, "#f7fbff"), (1, "#fff"))
FIRE = gradient("fi", (0, "#fff36b"), (.45, "#ffb400"), (.55, "#f04a00"), (1, "#b80010"))
def logo(high, squash=1): return block("OVERSTEER", high, 1.55, .42, 16, "miter", "butt", "url(#fi)", ((1.5, "#0a0a14", .22, .3), (1.15, "#0a0a14", 0, 0), (.75, "url(#ch)", 0, 0), (.3, "#1a0508", 0, 0)), defs=CHROMEY + FIRE, squash=squash)
def head(text, colour="#fff"): return (f'<div class="at" style="left:0;top:0;width:600px;height:64px;background:linear-gradient(90deg,{RED},#7d0a10 70%,{NIGHT})"></div><svg class="at" style="left:0;top:58px" width="600" height="12" viewBox="0 0 600 12"><path d="M0 0H600V6H410L402 12H0Z" fill="{NIGHT}"/><path d="M0 0H600V3H416L408 9H0Z" fill="{GOLD}"/></svg>'
    + at(24, 15, block(text, 31, 1.3, .5, 14, "miter", "butt", colour, ((.0, "#0006", .3, .35),))))
def num(n): return f'<div class="num" style="background:{RED};clip-path:polygon({"14px 0,100% 0,100% 100%,0 100%" if n % 2 else "0 0,calc(100% - 14px) 0,100% 100%,0 100%"})">{n}</div>'
def race(s,pos,lap,time,speed,rev,track=True):
    words(s,"POS",12,8,8,(255,210,60)); x=words(s,str(pos),12,14,26); words(s,"/8",x+1,29,11)
    words(s,"LAP",308,8,8,(255,210,60),right=True); words(s,lap,308,16,16,right=True)
    words(s,"TIME",160,6,8,(255,210,60),centre=True); words(s,time,160,14,12,centre=True)
    c=(272,196); pygame.draw.circle(s,(10,12,18),c,34); pygame.draw.circle(s,(200,205,215),c,34,2)
    for i in range(9):
        a=math.radians(140+i*32.5); p=lambda r:(c[0]+r*math.cos(a),c[1]+r*math.sin(a)); pygame.draw.line(s,(255,60,40) if i>6 else (240,240,240),p(26),p(31),2)
    a=math.radians(140+260*rev); pygame.draw.line(s,(255,70,40),c,(c[0]+25*math.cos(a),c[1]+25*math.sin(a)),2); pygame.draw.circle(s,(220,220,220),c,3)
    words(s,str(speed),272,203,13,centre=True); words(s,"KM/H",272,218,7,(255,210,60),centre=True)
    if track:
        pts=[(24,206),(20,190),(30,178),(46,182),(56,172),(74,176),(80,192),(66,202),(58,216),(38,218)]
        pygame.draw.lines(s,(0,0,0),True,pts,6); pygame.draw.lines(s,(235,235,235),True,pts,3)
        for p,k in (((46,182),(255,40,30)),((60,173),(60,120,255)),((76,182),(255,200,40))): pygame.draw.circle(s,(0,0,0),p,4); pygame.draw.circle(s,k,p,3)
SCENES = (                                      # scene, width, height, name, settings
    ("car", 1100, 1100, "ov_cover", "SET=1", "POST=1", "SMOKE=1.", "SLOPE=.32", "CAM=vec3(-2.55,.55,4.9)", "AIM=vec3(-.25,1.12,.1)", "ZOOM=2.35", "TILT=-.09", "STEER=-.42"),
    ("car", 1100, 1100, "ov_back", "SET=1", "CAM=vec3(2.2,1.2,-6.2)", "AIM=vec3(-.3,1.5,1.)", "ZOOM=1.7", "STEER=.1", "TAIL=1."),
    ("car", 320, 240, "ov_shot", "RETRO=1", "AA=1", "SET=1", "DUSK=0", "RIVALS=1", "R0=vec3(-2.6,0.,8.5)", "R1=vec3(2.1,0.,17.)", "R2=vec3(-3.,0.,33.)", "CAM=vec3(0.,2.3,-7.5)", "AIM=vec3(0.,.8,4.)", "ZOOM=1.9", "STEER=.1"),
    ("car", 320, 240, "ov_shot2", "RETRO=1", "AA=1", "SET=1", "DUSK=1", "RIVALS=1", "INLAND=-1.", "PHASE=2.6", "R0=vec3(3.,0.,-5.5)", "R1=vec3(-2.8,0.,-9.)", "R2=vec3(2.,0.,-19.)", "CAM=vec3(-3.,1.1,6.)", "AIM=vec3(.3,.7,0.)", "ZOOM=1.9"),
    ("car", 320, 240, "ov_shot3", "RETRO=1", "AA=1", "SET=1", "DUSK=1", "RIVALS=1", "INLAND=-1.", "PHASE=3.4", "R0=vec3(-2.6,0.,11.)", "R1=vec3(2.6,0.,20.)", "R2=vec3(-1.,0.,30.)", "CAM=vec3(0.,2.3,-7.5)", "AIM=vec3(0.,.8,4.)", "ZOOM=1.9", "TAIL=1."),
    ("car", 520, 260, "car_a", "DUSK=0", "ZOOM=5.2"),
    ("car", 520, 260, "car_b", "DUSK=0", "ZOOM=5.2", "PAINT=vec3(.015,.08,.5)", "STRIPE=vec3(.95,.75,.05)"),
    ("car", 520, 260, "car_c", "DUSK=0", "ZOOM=5.2", "PAINT=vec3(.85,.5,.01)", "STRIPE=vec3(.02)"),
    ("car", 520, 260, "car_d", "DUSK=0", "ZOOM=5.2", "PAINT=vec3(.75,.77,.8)", "STRIPE=vec3(.02,.1,.5)"),
    ("car", 520, 260, "car_e", "DUSK=0", "ZOOM=5.2", "PAINT=vec3(.02,.22,.07)", "STRIPE=vec3(.9,.9,.8)"),
    ("car", 520, 260, "car_f", "DUSK=0", "ZOOM=5.2", "PAINT=vec3(.02,.02,.025)", "STRIPE=vec3(.7,.03,.45)"),
)
def screens():
    shot("ov_shot",lambda s:race(s,3,"2/3","1:42.06",187,.72))
    shot("ov_shot3",lambda s:race(s,4,"1/3","0:31.88",203,.8))
    shot("ov_shot2",lambda s:words(s,"REPLAY",12,10,12,(255,210,60)))
def pictures():
    flat("ov_front", 1100, f'<img src="{pic("ov_cover.png")}" style="position:absolute"><div style="position:absolute;inset:0;background:linear-gradient(#0a0d2acc,#0a0d2a00 38%,#0000 74%,#0009)"></div>')
    for n in ("ov_back",): jpeg(n, 78)
    for n in ("ov_shot_x", "ov_shot2_x", "ov_shot3_x"): jpeg(n, 80)
P = []
P.append(("", f'<img class="fill" src="{pic("ov_front.jpg")}">{strip("3+", "ND-0117")}'
  + at(62, 26, logo(108, .665)) + at(88, 166, '<div style="font:700 19px B;color:#fff;letter-spacing:.5px;transform:skewX(-14deg);text-shadow:1px 2px 0 #000a">TWELVE CARS. SIX COUNTRIES. NO BRAKES.</div>')
  + at(478, 510, f'<div style="background:#0c0e14;border:2px solid #fff;color:#fff;text-align:center;padding:7px 0 8px;width:102px"><div style="font:700 19px/19px B;letter-spacing:-.5px">TALL<br>ORDER</div><div style="font:7px/8px B;letter-spacing:3px;margin-top:5px;color:{GOLD}">GAMES</div></div>')
  + at(82, 532, f'<div style="font:700 11px/15px B;color:#fff">INSTRUCTION<br>MANUAL</div>')
  + at(190, 522, f'<div style="width:62px;height:62px;border-radius:50%;background:{GOLD};color:#111;font:700 9.5px/11px B;text-align:center;padding-top:13px;transform:rotate(-12deg);box-shadow:0 0 0 2px #111 inset,1px 2px 0 #0008"><span style="font-size:17px;line-height:17px">1-2</span><br>PLAYERS<br>SPLIT</div>')))
toc = [("Getting started", 3), ("Controls", 4), ("On the road", 5), ("The garage", 6), ("Courses and drifting", 7), ("Help and credits", 8)]
P.append(("", f'<div class="fill" style="background:#f3f1ea"></div>{at(24, 22, warning(), 552)}'
  + at(24, 240, f'<div class="n" style="font-size:11.5px;line-height:1.45">{handling()}</div>', 250)
  + at(300, 244, f'<div style="background:{NIGHT};color:#fff;padding:14px 16px 8px;height:250px">{block("CONTENTS", 22, 1.3, .5, 14, fill=GOLD)}<div style="margin-top:12px">' + "".join(f'<div class="dots" style="margin-bottom:9px;font-size:12.5px"><b>{t}</b><i></i><b style="color:{GOLD}">{n}</b></div>' for t, n in toc) + "</div></div>", 276)
  + at(24, 398, f'<div style="border-left:6px solid {RED};padding-left:10px"><div class="n" style="font-size:11.5px"><b>STUCK ON A CORNER?</b><br>Ring the Oversteer Hint Line on<br><span style="font:700 17px B;color:{RED}">555 0142</span><br>Please ask whoever pays the bill first.</div></div>', 240)
  + at(60, 524, '<div style="font-size:9px;line-height:1.45;color:#444">Oversteer &copy; 1998 Tall Order Games. NOVADISC and the disc logo belong to nobody, because they do not exist. Any likeness to real cars, roads or driving instructors is accidental.</div>', 516) + num(2)))
P.append(("", head("GETTING STARTED") + at(24, 88, console(366)) + lines(((420, 128), (320, 128), (237, 166)), ((420, 214), (352, 214), (338, 199)), ((62, 326), (62, 214), (76, 199)), ((210, 326), (210, 262)), ((420, 262), (322, 262)), colour=RED)
  + at(426, 114, '<b>Disc lid</b><div class="n" style="font-size:11px">Place the disc inside, label up.</div>', 150) + at(426, 200, '<b>OPEN</b><div class="n" style="font-size:11px">Lifts the lid.</div>', 150) + at(426, 248, '<b>Memory card slot 2</b><div class="n" style="font-size:11px">Slot 1 is on the left.</div>', 160)
  + at(28, 328, "<b>POWER</b>") + at(166, 328, "<b>Controller ports</b>")
  + at(24, 364, f'<div class="n"><p><b>1.</b> Set up your NOVADISC 32 as its own manual describes. Make sure that the power is OFF before you put in a memory card.</p><p><b>2.</b> Insert the OVERSTEER disc and close the lid.</p><p><b>3.</b> Plug in the controllers and turn the power ON. Press START when the title appears.</p></div>', 330)
  + at(378, 350, f'<div style="background:{NIGHT};color:#fff;padding:10px 13px 6px;border-top:5px solid {GOLD}"><b style="color:{GOLD}">SAVING</b><div class="n" style="font-size:11.5px;margin-top:4px">Progress is saved after every race, if a memory card with <b>one free block</b> is in slot 1. Do not remove the card while the little tyre is spinning.</div></div>', 198)
  + shotframe("ov_shot2_x.jpg", 398, 486, 142, 0, NIGHT) + at(24, 514, f'<div style="font:700 13px/18px B;color:{RED};transform:skewX(-10deg)">LEAVE IT ALONE FOR A MINUTE<br>AND IT SHOWS YOU HOW IT IS DONE.</div>', 340, "padding-left:8px") + num(3)))
rows = (("Accelerate", "A"), ("Brake, then reverse", "C"), ("Handbrake", "B"), ("Change the view", "D"))
P.append(("", head("CONTROLS") + at(108, 130, pad(384)) + lines(((150, 112), (165, 112), (165, 142)), ((452, 112), (435, 112), (435, 142)), ((96, 228), (178, 228)), ((282, 300), (282, 242)), ((319, 324), (319, 242)), ((516, 178), (411, 190)), ((516, 213), (441, 222)), ((516, 258), (411, 256)), ((367, 346), (367, 236)), colour=NIGHT)
  + at(24, 94, "<b>L</b><br>Change down", 124, "text-align:right") + at(456, 94, "<b>R</b><br>Change up") + at(14, 212, "<b>Directional<br>buttons</b><br>Steer", 84, "text-align:right;font-size:11.5px")
  + at(518, 168, f"{key('D')} View") + at(518, 204, f"{key('B')} Slide") + at(518, 249, f"{key('A')} Go") + at(332, 347, f"{key('C')} Brake") + at(196, 291, "<b>SELECT</b><br>Horn", 80, "text-align:right;font-size:11px") + at(272, 324, "<b>START</b> Pause", 92, "text-align:center;font-size:11px")
  + at(24, 392, f'<table style="width:552px;font-size:12px">' + "".join(f'<tr style="background:{"#f0ede4" if i % 2 else "#fff"}"><td style="padding:5px 9px;width:44%"><b>{t}</b></td><td style="padding:5px 9px">{d}</td></tr>' for i, (t, d) in enumerate((("Accelerate", f"Hold {key('A')}"), ("Brake, then reverse", f"Hold {key('C')}"), ("Handbrake turn", f"Steer, then tap {key('B')} while holding {key('A')}"), ("Look behind you", "Hold L and R together"), ("Horn", "Press SELECT. It does not help.")))) + "</table>")
  + at(66, 548, '<div class="n" style="font-size:11px;color:#444">These are the standard controls. Four other layouts are under OPTIONS. The analogue wheel is supported, and makes everything harder.</div>', 500) + num(4)))
P.append(("", head("ON THE ROAD") + shotframe("ov_shot_x.jpg", 118, 124, 364, 0, NIGHT, 4) + lines(((100, 112), (140, 112), (140, 142)), ((300, 100), (300, 134)), ((498, 112), (460, 112), (460, 144)), ((100, 338), (150, 338)), ((498, 338), (456, 338)), ((300, 420), (300, 300)), ((498, 220), (352, 246)), colour="#fff", width=5.5, dot=6) + lines(((100, 112), (140, 112), (140, 142)), ((300, 100), (300, 134)), ((498, 112), (460, 112), (460, 144)), ((100, 338), (150, 338)), ((498, 338), (456, 338)), ((300, 420), (300, 300)), ((498, 220), (352, 246)), colour=NIGHT, width=2, dot=4)
  + at(14, 96, "<b>Position</b><div style='font-size:11px'>Out of eight.</div>", 92, "text-align:right;padding-right:10px") + at(230, 80, "<b>Race time</b>", 140, "text-align:center") + at(502, 96, "<b>Lap</b><div style='font-size:11px'>Three to a race.</div>", 90)
  + at(8, 320, "<b>Course map</b><div style='font-size:11px'>You are red.</div>", 100, "text-align:right;padding-right:10px") + at(502, 320, "<b>Speed</b><div style='font-size:11px'>Red means change up.</div>", 92) + at(502, 204, "<b>Rival</b><div style='font-size:11px'>Not a friend.</div>", 92) + at(230, 422, "<b>You</b>", 140, "text-align:center")
  + at(24, 452, f'<div class="n"><b style="color:{RED}">CHAMPIONSHIP</b><br>Six countries, three races each. Finish in the first three to go on to the next country. You have three retries.</div>', 172)
  + at(214, 452, f'<div class="n"><b style="color:{RED}">TIME ATTACK</b><br>You against the clock. Beat the record and a see-through copy of your best lap races beside you.</div>', 172)
  + at(404, 452, f'<div class="n"><b style="color:{RED}">SPLIT SCREEN</b><br>Two players, one television. Player two sits on the right, and may not look at the left half.</div>', 172) + num(5)))
cars = (("car_a", "FALCHION GT", 4, 4, 3, "All-rounder. Start here."), ("car_b", "SALAMANDER S2", 3, 5, 4, "Quick off the line."), ("car_c", "MARMALADE 88", 3, 4, 5, "Turns if you look at it."), ("car_d", "ICEBREAKER R", 5, 3, 2, "Fast, once it gets going."), ("car_e", "OLD FAITHFUL", 2, 3, 5, "Slow, forgiving, green."), ("car_f", "MIDNIGHT", 5, 5, 1, "Locked. See page 7."))
def bar(n): return f'<svg width="84" height="8" viewBox="0 0 84 8">' + "".join(f'<path d="M{i*17+3} 0H{i*17+16}L{i*17+13} 8H{i*17}Z" fill="{RED if i < n else "#c9c5b8"}"/>' for i in range(5)) + "</svg>"
P.append(("", head("THE GARAGE") + '<div class="at" style="left:0;top:70px;width:600px;height:530px;background:linear-gradient(#fff,#e9e5d8)"></div>'
  + at(24, 82, "<div class='n'>Twelve cars are waiting. These six are the ones that people argue about.</div>", 552)
  + "".join(at(20 + 284 * (i % 2), 108 + 152 * (i // 2), f'<div style="width:276px;height:144px;background:#fff;border:1.5px solid {NIGHT};position:relative"><div style="background:{NIGHT};color:#fff;font:700 12.5px/21px B;padding-left:9px">{name}</div><div class="at" style="left:0;top:21px;width:162px;height:86px;background:linear-gradient(#b9c4d8,#eef1f6 60%,#9aa1ad 61%,#d8dbe0)"></div><img class="at" src="{pic(f + ".png")}" style="left:-7px;top:22px;width:176px">' + "".join(f'<div class="at" style="left:172px;top:{26 + 27 * j}px;font:700 8.5px/11px B">{lab}{bar(v)}</div>' for j, (lab, v) in enumerate((("TOP SPEED", a), ("ACCELERATION", b), ("GRIP", c)))) + f'<div class="at" style="left:9px;bottom:7px;font-size:11.5px">{note}</div></div>') for i, (f, name, a, b, c, note) in enumerate(cars)) + num(6)))
tracks = (("Costa Brusca", "Easy", "M6 30C2 14 20 4 34 10S58 2 72 8S86 34 70 38S50 26 40 38S10 46 6 30Z"), ("Fjordheim", "Easy", "M8 10H60Q82 10 78 26T50 32T30 44T8 34Z"), ("Red Mesa", "Medium", "M6 42L22 8L40 30L56 6L82 20L70 44L46 38Z"), ("Port Umber", "Medium", "M8 8H34V22H52V8H80V42H60V32H24V42H8Z"), ("Monte Sbando", "Hard", "M8 44Q2 34 16 34H60Q74 34 72 27T56 22H26Q14 22 16 15T30 8H80Q88 22 82 44Z"), ("Loop Zero", "Silly", "M44 25C20 -6 2 8 6 26S26 50 44 25S84 2 82 26S66 54 44 25Z"))
P.append(("", head("COURSES AND DRIFTING") + "".join(at(24 + 92 * i, 84, f'<div style="width:84px"><svg width="84" height="50" viewBox="0 0 88 52"><path d="{d}" fill="none" stroke="{NIGHT}" stroke-width="7" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="#fff" stroke-width="1.4" stroke-dasharray="4 3"/></svg><div style="font:700 10px/13px B;margin-top:4px">{t}</div><div style="font-size:10px;color:{RED}">{h}</div></div>') for i, (t, h, d) in enumerate(tracks))
  + at(24, 184, f'<div style="font:700 17px B;color:{RED};transform:skewX(-12deg);padding-left:6px">HOW TO GO SIDEWAYS ON PURPOSE</div>')
  + at(24, 212, f'<svg width="300" height="236" viewBox="0 0 300 236"><rect width="300" height="236" fill="#cfe0b4"/><path d="M40 246V150Q40 42 150 42H310" fill="none" stroke="#fff" stroke-width="86"/><path d="M40 246V150Q40 42 150 42H310" fill="none" stroke="#3b3e46" stroke-width="78"/><path d="M40 246V150Q40 42 150 42H310" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="12 10"/><path d="M64 236V170Q60 70 160 66Q230 62 300 26" fill="none" stroke="{GOLD}" stroke-width="4" stroke-dasharray="7 5"/>' + "".join(f'<g transform="translate({x} {y}) rotate({a})"><rect x="-9" y="-17" width="18" height="34" rx="5" fill="{RED}" stroke="#111" stroke-width="1.5"/><rect x="-6.5" y="-6" width="13" height="6" rx="2" fill="#111"/><rect x="-6.5" y="8" width="13" height="4" rx="1" fill="#111"/><path d="M-3 -16V16M3 -16V16" stroke="#fff" stroke-width="1.6" opacity=".8"/></g><circle cx="{bx}" cy="{by}" r="10" fill="#fff" stroke="#111" stroke-width="1.5"/><text x="{bx}" y="{by+4.6}" font-family="B" font-weight="700" font-size="13" text-anchor="middle">{n}</text>' for n, x, y, a, bx, by in ((1, 64, 200, 0, 96, 200), (2, 76, 126, 62, 112, 140), (3, 150, 67, 112, 152, 104), (4, 252, 46, 78, 250, 96))) + "</svg>")
  + at(342, 210, f'<div class="n"><p><b>1.</b> Arrive too fast. This part comes naturally.</p><p><b>2.</b> Steer into the corner, tap {key("B")} and let go of {key("A")} for a moment. The back of the car steps out.</p><p><b>3.</b> Steer the <b>other way</b> and hold {key("A")} again. Small taps keep the slide going.</p><p><b>4.</b> Straighten up. The longer the slide, the bigger the push you get at the end.</p></div>', 234)
  + shotframe("ov_shot3_x.jpg", 392, 414, 184, 3, "#fff", 4) + at(24, 466, f'<div style="background:{GOLD};padding:10px 13px;border:2px solid #111"><div class="n" style="font-size:12px"><b>PIT-LANE GOSSIP</b><br>Win every race in one country without touching a barrier, and somebody leaves the keys to MIDNIGHT on your desk.</div></div>', 336) + num(7)))
P.append(("", f'<img class="fill" src="{pic("ov_back.jpg")}"><div class="fill" style="background:linear-gradient(#0a0d2ae0,#0a0d2a55 45%,#0a0d2ad8 80%)"></div>' + at(24, 20, logo(62))
  + at(24, 106, f'<div style="color:#fff"><div class="n" style="font-size:12px"><b style="color:{GOLD}">HELP</b><br>If the disc will not load, clean it, then try again. If it still will not load, write to Customer Care, Tall Order Games, 1 Pretend Street, Nowhere, and enclose the disc, your receipt and a drawing of a car.</div></div>', 262)
  + at(314, 106, f'<div style="color:#fff"><div class="n" style="font-size:12px"><b style="color:{GOLD}">90-DAY PROMISE</b><br>We will replace a disc that arrives faulty. We will not replace one that has been used as a coaster, a mirror or a wheel.</div></div>', 262)
  + shotframe("ov_shot_x.jpg", 30, 236, 172, -3) + shotframe("ov_shot2_x.jpg", 214, 228, 172, 1.5) + shotframe("ov_shot3_x.jpg", 398, 236, 172, 3)
  + at(24, 404, f'<div style="color:#fff;display:grid;grid-template-columns:repeat(3,1fr);gap:4px 16px;font-size:10.5px;line-height:1.45"><div><b style="color:{GOLD}">DESIGN</b><br>Marjorie Clutch</div><div><b style="color:{GOLD}">PROGRAMMING</b><br>Otto Bahn, Dee Rail</div><div><b style="color:{GOLD}">CARS</b><br>Axel Grease</div><div><b style="color:{GOLD}">ROADS</b><br>Terry Mack</div><div><b style="color:{GOLD}">MUSIC</b><br>The Hubcaps</div><div><b style="color:{GOLD}">TESTING</b><br>Somebody\'s nephew</div></div>', 552)
  + at(24, 536, '<div style="font-size:9px;line-height:1.45;color:#dde">OVERSTEER is not a real game, and nobody made it in 1998. This manual was made up in 2026 to try out eManuAL, the manual reader. &copy;&nbsp;2026&nbsp;Benjamin&nbsp;Gorman. You may share and change it under the GNU GPL, version 3.</div>', 390)
  + at(462, 528, '<div style="background:#fff;padding:6px 8px 3px;width:114px"><svg width="98" height="32" viewBox="0 0 98 32">' + "".join(f'<rect x="{x}" width="{w}" height="32"/>' for x, w in zip((0, 4, 9, 13, 18, 24, 27, 33, 37, 43, 48, 51, 57, 62, 66, 72, 77, 81, 87, 92, 96), (2, 1, 3, 1, 4, 1, 2, 3, 1, 3, 1, 4, 1, 2, 4, 1, 3, 2, 1, 3, 2))) + '</svg><div style="font:8px/11px B;letter-spacing:1.6px">0 55501 42000 7</div></div>')))
def make(folder):
    manual(WORK / "oversteer.pdf", "Oversteer", P)
    scan(WORK / "oversteer.pdf", folder / "Oversteer.pdf", 1997, rough=True)
