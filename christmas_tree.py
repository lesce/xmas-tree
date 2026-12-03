"""A slowly turning, illuminated ASCII Christmas tree."""

import math
import os
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np
import pygame

from scenery import WinterScene
from tree_model import Tree


TURN_SECONDS = 36.0


class GlyphCanvas:
    def __init__(self):
        # Menlo is included with macOS. On other systems ask SDL for a local font.
        menlo = Path("/System/Library/Fonts/Menlo.ttc")
        self.font_path = str(menlo) if menlo.exists() else pygame.font.match_font(
            "dejavusansmono,consolas,liberationmono,couriernew,monospace"
        )
        self.stamps = []
        self.lights = []

    @lru_cache(maxsize=128)
    def font(self, size):
        return pygame.font.Font(self.font_path, size)

    @lru_cache(maxsize=8192)
    def stamp(self, char, color, size):
        image = self.font(size).render(char, True, color)
        return image, image.get_width() / 2, image.get_height() / 2

    def glyph(self, x, y, char, color, size):
        image, mid_x, mid_y = self.stamp(char, color, size)
        self.stamps.append((image, (round(x - mid_x), round(y - mid_y))))

    @lru_cache(maxsize=1024)
    def halo(self, color, radius, intensity):
        # The light falls continuously to black at the edge of its additive stamp.
        axis = np.arange(-radius, radius + 1, dtype=np.float32) / radius
        distance = axis[:, None] ** 2 + axis[None, :] ** 2
        falloff = np.maximum(0, 1 - distance) ** 3
        rgb = falloff[..., None] * np.array(color) * (intensity / 32)
        return pygame.surfarray.make_surface(rgb.astype(np.uint8))

    def glow(self, x, y, color, radius, strength):
        radius = max(1, round(radius))
        intensity = min(32, max(0, round(strength * 32)))
        light = self.halo(color, radius, intensity)
        self.lights.append((light, (round(x) - radius, round(y) - radius)))

    def flush(self, screen):
        screen.fblits(self.lights, pygame.BLEND_RGB_ADD)
        self.lights.clear()
        screen.fblits(self.stamps)
        self.stamps.clear()


def night_sky(width, height, center, top, tree_height):
    """Soft pools of color behind the glyphs, painted once at each window size."""
    # Low-resolution lighting keeps very large and Retina windows inexpensive.
    nx, ny = max(2, width // 5), max(2, height // 5)
    x = (np.linspace(0, width, nx)[:, None] - center) / tree_height
    y = (np.linspace(0, height, ny)[None, :] - top) / tree_height
    air = np.exp(-((x / 0.57) ** 2 + ((y - 0.56) / 0.8) ** 2))
    gold = np.exp(-((x / 0.13) ** 2 + ((y - 0.06) / 0.14) ** 2))
    snow = np.exp(-((x / 0.48) ** 2 + ((y - 1.0) / 0.065) ** 2))
    rgb = (np.array([6, 12, 22]) + air[..., None] * [5, 15, 17]
           + gold[..., None] * [18, 11, 2] + snow[..., None] * [4, 9, 10])
    sky = pygame.surfarray.make_surface(rgb.astype(np.uint8))
    return pygame.transform.smoothscale(sky, (width, height))


class Animation:
    def __init__(self):
        self.canvas = GlyphCanvas()
        self.scenery = WinterScene(period=TURN_SECONDS)
        self.tree = Tree()
        self.size = None

    def draw(self, screen, seconds):
        width, height = screen.get_size()
        if self.size != (width, height):
            self.size = (width, height)
            self.tree_height = min(height * 0.83, width * 1.08)
            self.center = width / 2
            self.top = (height - self.tree_height) / 2 - height * 0.012
            self.sky = night_sky(width, height, self.center, self.top, self.tree_height)

        time = seconds % TURN_SECONDS
        screen.blit(self.sky, (0, 0))
        self.scenery.draw(self.canvas, screen.get_rect(), time, self.top + self.tree_height)
        self.tree.draw(self.canvas, self.center, self.top, self.tree_height,
                       math.tau * time / TURN_SECONDS)
        self.canvas.flush(screen)


def main():
    pygame.display.init()
    pygame.font.init()
    try:
        desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
        size = (min(960, int(desktop_w * 0.9)), min(760, int(desktop_h * 0.85)))
        screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        pygame.display.set_caption("Christmas in ASCII")
        animation = Animation()
        clock = pygame.time.Clock()
        seconds = 0.0
        paused = False
        while True:
            delta = clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    if event.key == pygame.K_SPACE:
                        paused = not paused
            if not paused:
                seconds += delta
            animation.draw(screen, seconds)
            pygame.display.flip()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
