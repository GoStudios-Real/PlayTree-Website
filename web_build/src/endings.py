"""PLAYTREE Endings - multiple endings based on player choices and progress.
Endings unlock after completing Chapter 0. Which ending you get depends on:
- Bosses defeated, creatures tamed, cores restored, hours played, mode
- Choices made through the story (tracked via flags)
"""
import pygame
import math
import random
from config import WIDTH, HEIGHT

GREEN = (85, 239, 120)
GOLD = (255, 215, 80)
PINK = (255, 120, 200)

ENDINGS = {
    "restorer": {
        "name": "THE RESTORER",
        "color": GREEN,
        "condition": "Restore all 5 Tree Cores",
        "text": [
            "The last Core ignites. Light floods the floating islands.",
            "The PlayTree rises again — its branches touch every sky.",
            "Corruption fades. Forests return. Creatures flourish.",
            "You are remembered as the one who restored balance.",
            "AWAKEN. REBUILD. RESTORE BALANCE.",
        ],
    },
    "warden": {
        "name": "THE WARDEN",
        "color": (120, 200, 255),
        "condition": "Tame 5 creatures + restore 3 Cores",
        "text": [
            "You did not walk alone. Your creatures walked with you.",
            "Foxes, dragons, owls, wolves — a living army of friends.",
            "Together you hold back the darkness at the tree's roots.",
            "The world sleeps safe under your companion's watch.",
            "BALANCE IS KEPT BY THOSE WHO CARE.",
        ],
    },
    "conqueror": {
        "name": "THE CONQUEROR",
        "color": (255, 90, 90),
        "condition": "Defeat all bosses under 10 minutes",
        "text": [
            "The bosses fell before the world could blink.",
            "You carved a path through corruption like a storm.",
            "The islands are quiet — quieter than they should be.",
            "Power restored the land. Will it keep it safe?",
            "STRENGTH WITHOUT WISDOM IS A SHADOW.",
        ],
    },
    "architect": {
        "name": "THE ARCHITECT",
        "color": (200, 160, 100),
        "condition": "Build 20 structures + restore 2 Cores",
        "text": [
            "Where there was ruin, you raised walls and halls.",
            "Your fortress became a refuge for every wandering soul.",
            "The PlayTree grows through your greatest creation.",
            "Civilization returns — brick by brick, root by root.",
            "THE WORLD IS WHAT WE BUILD TOGETHER.",
        ],
    },
    "wanderer": {
        "name": "THE WANDERER",
        "color": (180, 180, 200),
        "condition": "Play 2+ hours without finishing main story",
        "text": [
            "You walked every path and saw every sunrise.",
            "You never finished the chapter — but you lived it.",
            "Some stories are not about endings. They are about the road.",
            "The forest remains. You remain. That is enough.",
            "THE JOURNEY IS THE REWARD.",
        ],
    },
    "shadow": {
        "name": "THE SHADOW",
        "color": (180, 100, 255),
        "condition": "Complete Hollow Throne with low HP",
        "text": [
            "You stood before the Hollow King with nothing left.",
            "One strike. One breath. One impossible victory.",
            "The throne cracked. The darkness screamed.",
            "You survived — and the world will never forget it.",
            "EVEN IN THE DARK, ONE SPARK IS ENOUGH.",
        ],
    },
}


def determine_ending(stats):
    """Pick ending based on player stats."""
    bosses = stats.get("bosses", 0)
    tamed = stats.get("tamed", 0)
    cores = stats.get("cores", 0)
    buildings = stats.get("buildings", 0)
    hours = stats.get("hours", 0)
    fast = stats.get("speedrun", False)
    low_hp = stats.get("low_hp_finish", False)

    if low_hp and bosses >= 4:
        return "shadow"
    if fast and bosses >= 4:
        return "conqueror"
    if cores >= 5 or bosses >= 5:
        return "restorer"
    if tamed >= 5 and cores >= 3:
        return "warden"
    if buildings >= 20 and cores >= 2:
        return "architect"
    if hours >= 2:
        return "wanderer"
    return "restorer"


class EndingSequence:
    def __init__(self):
        self.active = False
        self.ending = None
        self.key = None
        self.t = 0.0
        self.line = 0
        self.font = None

    def start(self, stats):
        self.key = determine_ending(stats)
        self.ending = ENDINGS[self.key]
        self.active = True
        self.t = 0.0
        self.line = 0

    def update(self, dt):
        if not self.active:
            return
        self.t += dt
        self.line = min(len(self.ending["text"]) - 1, int(self.t / 3.5))

    def handle_event(self, event):
        if not self.active:
            return False
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            if self.t > 2:
                self.active = False
                return True
        return True

    def draw(self, screen):
        if not self.active:
            return
        e = self.ending
        col = e["color"]
        screen.fill((5, 8, 12))
        # animated starfield / particles
        for i in range(60):
            a = self.t * 0.5 + i * 2
            x = WIDTH//2 + math.cos(a) * (100 + i*12)
            y = HEIGHT//2 + math.sin(a) * (60 + i*6)
            alpha = int(80 + 100*math.sin(a*2))
            pygame.draw.circle(screen, (*col[:3], alpha) if False else
                               tuple(int(c*0.6) for c in col), (int(x)%WIDTH, int(y)%HEIGHT), 2)
        # glowing emblem
        cx, cy = WIDTH//2, HEIGHT//2
        pulse = 1 + 0.04*math.sin(self.t*2)
        for i in range(6, 0, -1):
            r = int((60 + i*12)*pulse)
            pygame.draw.circle(screen, tuple(int(c*0.25) for c in col), (cx, cy), r, 2)
        pygame.draw.circle(screen, col, (cx, cy), int(40*pulse))
        # title
        f = pygame.font.Font(None, 54)
        s = f.render(e["name"], True, col)
        screen.blit(s, (cx - s.get_width()//2, 60))
        sub = pygame.font.Font(None, 20).render(f"ENDING UNLOCKED — {e['condition']}", True, GOLD)
        screen.blit(sub, (cx - sub.get_width()//2, 125))
        # text lines with fade
        ff = pygame.font.Font(None, 26)
        for i, line in enumerate(e["text"][:self.line+1]):
            a = 255 if i < self.line else int(255 * min(1, (self.t % 3.5)/1.5))
            ls = ff.render(line, True, (220, 230, 220))
            ls.set_alpha(a)
            screen.blit(ls, (cx - ls.get_width()//2, 220 + i*46))
        if self.t > 3:
            hint = pygame.font.Font(None, 16).render("Press any key to continue", True, (120, 140, 120))
            screen.blit(hint, (cx - hint.get_width()//2, HEIGHT - 40))
