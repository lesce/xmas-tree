"""A rotating evergreen assembled entirely from printable ASCII characters."""

from math import cos, pi, sin, tau

import numpy as np


# Each material has a small fixed ramp so a renderer can reuse its glyph surfaces.
_COLORS = (
    ((16, 49, 43), (92, 167, 102)),       # inner needles
    ((18, 68, 53), (112, 204, 137)),      # branches
    ((28, 83, 64), (177, 229, 163)),     # fresh tips
    ((148, 100, 48), (255, 207, 112)),   # gold wire
    ((164, 33, 56), (255, 103, 115)),    # ruby glass
    ((159, 102, 39), (255, 209, 112)),   # amber glass
    ((73, 128, 135), (171, 230, 227)),   # ice blue glass
    ((172, 102, 107), (255, 182, 169)),  # blush glass
    ((156, 117, 58), (255, 242, 174)),   # fairy lights
)
_RAMPS = [
    [tuple(round(a + (b - a) * step / 7) for a, b in zip(low, high))
     for step in range(8)]
    for low, high in _COLORS
]


class Tree:
    """Draw onto a canvas that supports centered ASCII glyphs and light halos."""

    def __init__(self, seed=2412):
        rng = np.random.default_rng(seed)
        points = []
        symbols = []

        def point(theta, radius, y, mark, material, size, tint=0.0, pulse=0.0):
            points.append((theta, radius, y, material, size, tint, pulse))
            symbols.append(mark)

        # Successive whorls start high inside the previous skirt of needles.
        # Each branch splits into smaller fans as it approaches the silhouette.
        for level in range(9):
            depth = level / 8
            edge_y = 0.192 + 0.702 * depth
            radius = 0.039 + 0.317 * depth ** 0.94
            branch_height = 0.102 + 0.072 * depth
            count = 7 + level
            offset = level * 2.39996
            twigs = []
            for branch in range(count):
                branch_twigs = []
                twigs.append(branch_twigs)
                theta = offset + tau * (branch + rng.uniform(-0.12, 0.12)) / count
                length = radius * rng.uniform(0.94, 1.035)
                tip_y = edge_y + rng.uniform(-0.009, 0.009)
                curl = rng.uniform(-0.10, 0.10)
                nodes = 5 + level
                for node in range(nodes):
                    t = (node + 1) / nodes
                    angle = theta + curl * t
                    r = length * (0.10 + 0.90 * t)
                    y = tip_y - branch_height * (1 - t) ** 1.55
                    mark = rng.choice(["/", "/", "v", "Y", "x", "+"])
                    point(angle, r, y, mark, int(t > 0.35) + int(t > 0.85),
                          rng.uniform(0.021, 0.028), rng.uniform(-0.13, 0.06))
                    if t > 0.52:
                        branch_twigs.append((angle, r, y))
                    if node == nodes - 1:
                        continue
                    for side in (-1, 1):
                        spread = (0.28 + 0.72 * sin(pi * t)) / count * 2.5
                        mark = rng.choice(["/", "/", "/", "v", "x", "'"])
                        point(angle + side * spread, r + 0.012 * t,
                              y + 0.009 + 0.008 * sin(pi * t), mark,
                              int(t > 0.48) + int(t > 0.88),
                              rng.uniform(0.017, 0.025), rng.uniform(-0.12, 0.12))

            # Choose an actual twig on each decorated branch so the bauble
            # stays attached to its needles through every rotation.
            ornaments = 3 + round(level * 1.4)
            for number in range(ornaments):
                branch = (int((number + 0.5) * count / ornaments) + 3 * level) % count
                candidates = twigs[branch]
                theta, r, twig_y = candidates[rng.integers(len(candidates))]
                material = int(rng.choice([4, 4, 4, 5, 5, 6, 7]))
                mark = str(rng.choice(["o", "O", "@", "0"], p=[0.30, 0.35, 0.25, 0.10]))
                size = rng.uniform(0.026, 0.036)
                if number % 3 == 0:
                    mark = "O"
                    size = rng.uniform(0.040, 0.047)
                point(theta, r, twig_y + 0.003, "|", 3, 0.014, 0.2)
                point(theta, r, twig_y + 0.006 + size * 0.36, mark, material, size, 0.18)

        # A beaded garland winds around the same 3-D cone as the branches.
        # Its shallow swags curve down between the little lamps.
        turns = 4.2
        samples = 390
        for index in range(samples):
            t = index / (samples - 1)
            theta = 0.42 + tau * turns * t
            y = 0.169 + 0.694 * t + 0.013 * (1 - cos(3 * theta))
            r = 0.029 + 0.335 * t
            if index % 11 == 2:
                point(theta, r + 0.005, y, "+", 8, 0.025, 0.23,
                      rng.uniform(0.1, tau))
            else:
                point(theta, r, y, ".", 3, 0.019, 0.20)

        values = np.asarray(points)
        self.angles, self.radii, self.y = values[:, :3].T
        self.materials = values[:, 3].astype(int)
        self.sizes, self.tints, self.phases = values[:, 4:].T
        self.light_cycles = 9 + np.arange(len(points)) % 6
        self.symbols = symbols
        self.star = FoldedStar()

    def draw(self, canvas, center_x, top_y, height, angle):
        """Project the model at a rotation in radians."""
        if height <= 0:
            return
        self._draw_trunk(canvas, center_x, top_y, height)

        theta = self.angles + angle
        horizontal, facing = np.sin(theta), np.cos(theta)
        z = self.radii * facing
        x = center_x + height * self.radii * horizontal
        y = top_y + height * (self.y + z * 0.10)
        shade = 0.42 + facing * 0.31 - horizontal * 0.18 + self.tints
        lights = self.phases > 0
        pulse = (np.sin(angle * self.light_cycles + self.phases) + 1) / 2
        shade[lights] = 0.54 + pulse[lights] * 0.46
        bands = np.rint(np.clip(shade, 0, 1) * 7).astype(int).tolist()
        sizes = np.maximum(3, np.rint(height * self.sizes)).astype(int).tolist()
        # The rear of a bauble or string is hidden by the opaque core of the tree.
        # Backlit needles can still peek through the gaps between branches.
        visible = (self.materials < 3) | (facing > -0.15)
        indices = np.nonzero(visible)[0]
        for i in indices[np.argsort(z[indices], kind="stable")].tolist():
            char = self.symbols[i]
            if char == "/" and horizontal[i] > 0:
                char = "\\"
            elif lights[i] and pulse[i] > 0.82:
                char = "*"
            material = self.materials[i]
            color = _RAMPS[material][bands[i]]
            size = sizes[i]
            px, py = x[i], y[i]
            canvas.glyph(px, py, char, color, size)
            if 4 <= material <= 7:
                # A narrow highlight swells and recedes on each glass surface.
                # Whole cycles per turn keep its motion continuous at the loop seam.
                phase = angle * (5 + i % 4) + self.angles[i] * 2.4
                glint = ((1 + cos(phase)) * 0.5) ** 18
                canvas.glow(px, py, color, height * 0.025, 0.20 + 0.16 * glint)
                if char == "O":
                    canvas.glyph(px, py, "o", color, max(3, round(size * 0.63)))
                highlight = "+" if glint > 0.20 else "."
                canvas.glyph(px - size * 0.16, py - size * 0.17, highlight,
                             (255, 241, 211), max(3, round(size * (0.28 + 0.48 * glint))))
            elif material == 8:
                intensity = pulse[i]
                canvas.glow(px, py, color, height * 0.026, 0.12 + 0.34 * intensity ** 2)
                if intensity > 0.87:
                    crest = (intensity - 0.87) / 0.13
                    ray = size * 0.78 * crest
                    ray_size = max(3, round(size * (0.28 + 0.36 * crest)))
                    for side in (-1, 1):
                        canvas.glyph(px + ray * side, py, "-", color, ray_size)
                        canvas.glyph(px, py + ray * side, "|", color, ray_size)
                    canvas.glyph(px, py, "+", (255, 250, 219), ray_size)

        self.star.draw(canvas, center_x, top_y, height, angle)

    @staticmethod
    def _draw_trunk(canvas, cx, top, height):
        rows = ("|/|", "|Y|", "||/", "|/|", "/|\\")
        for row, marks in enumerate(rows):
            for col, mark in enumerate(marks):
                canvas.glyph(cx + (col - 1) * height * 0.010,
                             top + (0.901 + row * 0.021) * height,
                             mark, [(113, 84, 56), (153, 109, 66), (90, 71, 51)][col],
                             max(3, round(height * 0.026)))


class FoldedStar:
    """A five-point gold ornament with a raised center on each side."""

    def __init__(self):
        angles = np.arange(10) * pi / 5 - pi / 2
        radii = np.tile([1.0, 0.42], 5)
        rim = np.column_stack((radii * np.cos(angles), radii * np.sin(angles), np.zeros(10)))
        faces = []
        for depth in (0.34, -0.34):
            for i, vertex in enumerate(rim):
                faces.append([(0, 0, depth), vertex, rim[(i + 1) % 10]])
        self.faces = np.asarray(faces)
        hubs, starts, ends = self.faces.transpose(1, 0, 2)
        normals = np.cross(starts - hubs, ends - hubs)
        normals[10:] *= -1  # The second set of folds faces away from the first.
        self.normals = normals / np.linalg.norm(normals, axis=1, keepdims=True)

    def draw(self, canvas, cx, top, height, angle):
        radius = height * 0.052
        cy = top + height * 0.057
        size = max(4, round(height * 0.013))
        c, s = cos(angle), sin(angle)
        yaw = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        faces = self.faces @ yaw
        normals = self.normals @ yaw
        visible = normals[:, 2] - 0.10 * normals[:, 1] > 0
        # Use the branches' projection so the star turns about the same vertical axis.
        projected = faces[:, :, :2].copy()
        projected[:, :, 1] += 0.10 * faces[:, :, 2]
        projected *= radius
        projected += (cx, cy)
        light = np.maximum(0, normals @ [-0.49, -0.51, 0.70])
        specular = np.maximum(0, normals @ [-0.26, -0.33, 0.906]) ** 20

        canvas.glyph(cx, top + height * 0.098, "|", (219, 161, 76),
                     max(5, round(height * 0.021)))
        canvas.glow(cx, cy, (255, 219, 137), height * 0.065, 0.30)
        for i in np.argsort(faces[:, :, 2].mean(axis=1)):
            if not visible[i]:
                continue
            hub, start, end = projected[i]
            brass = _RAMPS[3][round(1 + 6 * light[i])]
            gold = _RAMPS[8][round(2 + 5 * light[i])]
            # Beads along the rim and ribs keep the folded surface legible as ASCII.
            for step in range(6):
                t = step / 6
                x, y = start + t * (end - start)
                canvas.glyph(x, y, "+" if step == 0 else "*", gold, size)
                x, y = hub + t * (start - hub)
                canvas.glyph(x, y, "+" if i % 2 == 0 else ".", brass, size)
            if specular[i] > 0.30:
                # A glint catches the raised fold as it turns through the light.
                x, y = 0.52 * hub + 0.31 * start + 0.17 * end
                flash = (255, 249, 211)
                canvas.glow(x, y, flash, radius * 0.42, specular[i] * 0.33)
                canvas.glyph(x, y, "+", flash, max(4, round(size * (1 + specular[i]))))
