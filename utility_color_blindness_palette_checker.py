"""Simulate colour-vision deficiency and check palette distinguishability."""
import math

# Machado et al. (2009) simulation matrices at severity 1.0.
MATRICES = {
    "protanopia": [(0.567, 0.433, 0.0), (0.558, 0.442, 0.0), (0.0, 0.242, 0.758)],
    "deuteranopia": [(0.625, 0.375, 0.0), (0.7, 0.3, 0.0), (0.0, 0.3, 0.7)],
    "tritanopia": [(0.95, 0.05, 0.0), (0.0, 0.433, 0.567), (0.0, 0.475, 0.525)],
    "achromatopsia": [(0.299, 0.587, 0.114)] * 3,
}


def hex_to_rgb(value):
    value = value.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"expected RRGGBB, got {value!r}")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def simulate(rgb, deficiency):
    matrix = MATRICES[deficiency]
    return tuple(sum(row[i] * rgb[i] for i in range(3)) for row in matrix)


def colour_distance(a, b):
    """Redmean approximation of perceptual colour difference."""
    r_mean = (a[0] + b[0]) / 2
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return math.sqrt((2 + r_mean / 256) * dr * dr + 4 * dg * dg
                     + (2 + (255 - r_mean) / 256) * db * db)


def relative_luminance(rgb):
    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b):
    la, lb = relative_luminance(a), relative_luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return round((lighter + 0.05) / (darker + 0.05), 2)


class PaletteChecker:
    def __init__(self, palette, min_distance=60.0):
        """palette: dict name -> hex colour."""
        self.palette = {name: hex_to_rgb(h) for name, h in palette.items()}
        self.min_distance = min_distance

    def simulated_palette(self, deficiency):
        return {name: rgb_to_hex(simulate(rgb, deficiency))
                for name, rgb in self.palette.items()}

    def confusable_pairs(self, deficiency):
        """Pairs that look too similar under one deficiency."""
        items = [(name, simulate(rgb, deficiency))
                 for name, rgb in self.palette.items()]
        pairs = []
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                dist = colour_distance(items[i][1], items[j][1])
                if dist < self.min_distance:
                    pairs.append((items[i][0], items[j][0], round(dist, 1)))
        return sorted(pairs, key=lambda p: p[2])

    def check_all(self):
        return {d: self.confusable_pairs(d) for d in MATRICES}

    def verdict(self):
        problems = {d: p for d, p in self.check_all().items() if p}
        if not problems:
            return "PASS: every pair stays distinguishable for all deficiencies."
        worst = min(p[0][2] for p in problems.values())
        return (f"FAIL: confusable pairs under {', '.join(problems)} "
                f"(closest distance {worst}, need >= {self.min_distance}).")

    def text_contrast(self, background="#FFFFFF"):
        bg = hex_to_rgb(background)
        return {name: contrast_ratio(rgb, bg)
                for name, rgb in self.palette.items()}


def demo():
    palette = {"red": "#D32F2F", "green": "#388E3C", "blue": "#1976D2",
               "orange": "#F57C00", "purple": "#7B1FA2", "teal": "#00897B"}
    checker = PaletteChecker(palette)
    for deficiency in MATRICES:
        print(deficiency, "simulated:", checker.simulated_palette(deficiency))
        pairs = checker.confusable_pairs(deficiency)
        print("  confusable:", pairs if pairs else "none")
    print(checker.verdict())
    print("Contrast on white:", checker.text_contrast())
    safe = PaletteChecker({"blue": "#0072B2", "orange": "#E69F00",
                           "black": "#000000", "yellow": "#F0E442"})
    print("Okabe-Ito subset:", safe.verdict())


if __name__ == "__main__":
    demo()
