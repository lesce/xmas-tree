"""Falling snow and low drifts drawn entirely with ASCII glyphs."""

from math import isfinite, sin, tau
from random import Random


class WinterScene:
    def __init__(self, seed=1225, period=36.0):
        if not isfinite(period) or period <= 0:
            raise ValueError("The snow period must be positive and finite.")
        self.period = period
        rng = Random(seed)
        self.flakes = []
        for _ in range(384):
            depth = rng.random() ** 1.6
            if depth < 0.45:
                glyph = rng.choice("..,'")
                color = (49, 81, 93)
            elif depth < 0.83:
                glyph = rng.choice(".*'+")
                color = (140, 173, 186)
            else:
                glyph = rng.choice("+*.")
                color = (175, 201, 207)
            self.flakes.append(
                (rng.random(), rng.random(), rng.random() * tau,
                 depth, glyph, color)
            )

        # Disjoint runs leave dark hollows between the edges of the drifts.
        self.drifts = []
        for row in range(3):
            runs = []
            pos = rng.uniform(-0.02, 0.03)
            while pos < 1:
                length = rng.uniform(0.034, 0.105)
                marks = "".join(rng.choices("._- ", weights=(5, 3, 2, 2), k=24))
                runs.append((pos, length, marks))
                pos += length + rng.uniform(0.025, 0.075)
            self.drifts.append(runs)

    def draw(self, canvas, rect, time, ground_y):
        """Draw behind the tree. All positions, including ground_y, are pixels."""
        x, y, width, height = rect
        if width <= 0 or height <= 0:
            return
        snow_height = min(height, max(0, ground_y - y))
        scale = min(1.5, max(0.6, height / 560))
        if snow_height > 0:
            cycle = (time % self.period) / self.period
            count = min(len(self.flakes), round(width * snow_height / (3480 * scale**2)))
            for u, v, phase, depth, glyph, color in self.flakes[:count]:
                speed = (8 + depth * 27) * scale
                # Complete a whole number of descents in one rotation.
                distance = speed * self.period
                passes = max(1, round(distance / snow_height))
                path = min(snow_height, distance / passes)
                fall = ((v + cycle * passes) % 1.0) * path
                altitude = (snow_height - path) * (phase / tau) + fall
                wind = 0.18 * fall + scale * (3 + 6 * depth) * sin(
                    tau * (2 + round(depth)) * cycle + phase
                )
                left = (u * width + wind) % width
                # A flake finishes fading before it wraps to the start of its path.
                fade = min(1.0, fall / (12 * scale), (path - fall) / (28 * scale))
                if fade < 0.12:
                    continue
                tint = color if fade == 1 else tuple(round(c * fade) for c in color)
                canvas.glyph(x + left, y + altitude, glyph, tint, round((8 + depth * 5) * scale))

        drift_colors = ((42, 65, 77), (57, 84, 92), (78, 108, 112))
        for row, runs in enumerate(self.drifts):
            step = (5 + row) * scale
            for start, length, marks in runs:
                count = round(width * length / step)
                for i in range(count):
                    glyph = marks[i % len(marks)]
                    if glyph == " ":
                        continue
                    left = start * width + i * step
                    u = left / width
                    rise = scale * (2.5 * sin(tau * (u * 1.7 + row * 0.2))
                                    + 1.6 * sin(tau * (u * 3.2 - row * 0.1)))
                    top = ground_y + scale * (-6 + row * 10) + rise
                    if 0 <= left < width and y <= top < y + height:
                        canvas.glyph(x + left, top, glyph, drift_colors[row], round((9 + row) * scale))
