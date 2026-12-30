# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Writes on the pretend games, at the 320 by 240 they would have had, then enlarges them."""
import pygame
from kit import F, WORK
pygame.font.init(); FONT = str(F / "DejaVuSans-Bold.ttf")
def words(s,t,x,y,size=10,colour=(255,255,255),edge=(0,0,0),right=False,centre=False):
    f=pygame.font.Font(FONT,size); a=f.render(t,False,colour); b=f.render(t,False,edge); w=a.get_width(); x=x-w if right else x-w//2 if centre else x
    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1),(1,1)): s.blit(b,(x+dx,y+dy))
    s.blit(a,(x,y)); return x+w
def shot(name,draw,**k):
    s=pygame.image.load(WORK / f"{name}.png"); b=pygame.Surface((320,240)); b.blit(s,(0,0)); draw(b)
    pygame.image.save(pygame.transform.scale(b,(960,720)),WORK / f"{name}_x.png")
