import random
from PIL import Image, ImageDraw, ImageFont


def make_mesa_image(width, height):
    """Draw a black mesa silhouette on a white background and return the image."""
    img = Image.new("L", (width, height), 255)  # grayscale, all white
    draw = ImageDraw.Draw(img)
    rng = random.Random(316)  # fixed seed, so the mesa is the same every run

    ground = int(height * 0.85)  # y of the ground line
    top = int(height * 0.30)     # y of the flat top
    steps = 8                    # points per side; more points = more ragged
    wobble = width // 40         # how far each side point can drift

    # Left side: climb from the base (bottom-left) to the top-left corner.
    left = []
    for i in range(steps + 1):
        t = i / steps
        x = width * (0.12 + 0.13 * t) + rng.randint(-wobble, wobble)
        y = ground - (ground - top) * t
        left.append((x, y))

    # Right side: built the same way, then reversed so it runs top to bottom.
    right = []
    for i in range(steps + 1):
        t = i / steps
        x = width * (0.88 - 0.13 * t) + rng.randint(-wobble, wobble)
        y = ground - (ground - top) * t
        right.append((x, y))
    right.reverse()

    # Joining the two sides closes the shape; the top edge between them is flat.
    draw.polygon(left + right, fill=0)

    # A low ground line across the whole width.
    draw.rectangle([0, ground, width, ground + height // 30], fill=0)
    return img


def make_tower_image(width, height):
    """Draw a rock tower like Devils Tower: about 1.5 times taller than wide, nearly
    vertical sides narrowing slightly to a flat top, a small rubble slope at the bottom,
    and thin vertical gaps down the face for its columns."""
    img = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(img)
    w, h = width, height
    ground, rubble_top, top = h * 0.85, h * 0.77, h * 0.05
    base_half, top_half = w * 0.135, w * 0.115  # half-widths of the face, bottom and top

    def face_x(frac, y):  # x across the face: frac -1 = left edge, 0 = center, 1 = right edge
        t = (rubble_top - y) / (rubble_top - top)  # 0 at the bottom of the face, 1 at the top
        return w * 0.5 + frac * (base_half + (top_half - base_half) * t)

    draw.polygon([(w * 0.5 - w * 0.19, ground), (face_x(-1, rubble_top), rubble_top),
                  (face_x(-1, top), top), (face_x(1, top), top),
                  (face_x(1, rubble_top), rubble_top), (w * 0.5 + w * 0.19, ground)], fill=0)

    # Column gaps: white lines that follow the face's slight taper. They must be about
    # 1.5 grid cells wide (w // 70) so they still show after shrinking to the grid.
    for frac in (-0.6, -0.2, 0.2, 0.6):
        draw.line([(face_x(frac, top + h * 0.03), top + h * 0.03),
                   (face_x(frac, rubble_top), rubble_top)], fill=255, width=w // 70)

    draw.rectangle([0, ground, w, ground + h // 30], fill=0)
    return img


def make_road_image(width, height):
    """Draw a straight road narrowing to a point on the horizon."""
    img = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(img)
    w, h = width, height
    horizon = int(h * 0.35)

    draw.rectangle([0, horizon - h // 60, w, horizon + h // 60], fill=0)  # horizon line
    draw.polygon([(w * 0.47, horizon), (w * 0.53, horizon), (w * 0.85, h), (w * 0.15, h)], fill=0)

    # Light center dashes that get longer as they come toward the viewer.
    y = horizon + h * 0.08
    while y < h:
        dash = (y - horizon) * 0.35
        half = w * 0.004 + (y - horizon) / h * w * 0.012
        draw.rectangle([w * 0.5 - half, y, w * 0.5 + half, y + dash], fill=255)
        y += dash * 2.2
    return img


def make_radio_image(width, height):
    """Draw a boxy tabletop radio with a speaker, a dial, and an antenna."""
    img = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(img)
    w, h = width, height
    ground = int(h * 0.85)
    left, right, top = w * 0.28, w * 0.72, h * 0.38

    draw.line([(right - w * 0.05, top), (w * 0.80, h * 0.05)], fill=0, width=w // 60)  # antenna
    draw.rounded_rectangle([left, top, right, ground], radius=h // 12, fill=0)  # body
    draw.ellipse([w * 0.33, h * 0.48, w * 0.47, h * 0.76], fill=255)  # speaker (light)
    draw.rectangle([w * 0.53, h * 0.50, w * 0.67, h * 0.58], fill=255)  # dial window (light)
    draw.ellipse([w * 0.57, h * 0.64, w * 0.63, h * 0.76], fill=255)  # tuning knob (light)
    draw.rectangle([0, ground, w, ground + h // 30], fill=0)
    return img


CHAR_ASPECT = 0.55  # a character cell's width / height (Consolas is about 0.55)


def load_grid(image, width):
    """Shrink the image to `width` columns and return rows of True (dark) / False (light)."""
    height = round(image.height / image.width * width * CHAR_ASPECT)
    small = image.convert("L").resize((width, height))
    return [[small.getpixel((x, y)) < 128 for x in range(width)] for y in range(height)]


def letters_only(text):
    """Lowercase letters of the text, with spaces and punctuation removed."""
    return [c for c in text.lower() if c.isalpha()]


def render(grid, text):
    """Build one panel in lowercase: light cells are spaces, dark cells take the
    next letter of the text, which repeats when it runs out."""
    letters = letters_only(text)
    i = 0
    lines = []
    for row in grid:
        line = ""
        for dark in row:
            if dark:
                line += letters[i % len(letters)]
                i += 1
            else:
                line += " "
        lines.append(line.rstrip())
    return "\n".join(lines).strip("\n")  # drop empty rows above and below the shape


def hide(art, words, rng):
    """Capitalize letters of the art, in reading order, so the capitals spell `words`.
    Positions are picked at random each time, and spread out along the panel.
    Returns None if the art does not contain the needed letters in order."""
    chars = list(art)
    spots = [i for i, c in enumerate(chars) if c.isalpha()]  # where the letters are
    target = letters_only(words)

    # Work backward to find the latest spot each target letter could use and still
    # leave room for the letters after it. If any letter has no spot, it cannot be spelled.
    latest, j = [0] * len(target), len(spots) - 1
    for t in reversed(range(len(target))):
        while j >= 0 and chars[spots[j]] != target[t]:
            j -= 1
        if j < 0:
            return None
        latest[t] = j
        j -= 1

    # Go forward choosing a random matching spot for each letter, preferring its own
    # even share of the panel so the capitals do not bunch together.
    prev = -1
    for t, letter in enumerate(target):
        lo = t * len(spots) // len(target)
        hi = (t + 1) * len(spots) // len(target)
        options = [k for k in range(max(prev + 1, lo), min(hi, latest[t] + 1))
                   if chars[spots[k]] == letter]
        if not options:  # nothing in its share: fall back to any spot that still works
            options = [k for k in range(prev + 1, latest[t] + 1) if chars[spots[k]] == letter]
        prev = rng.choice(options)
        chars[spots[prev]] = letter.upper()
    return "".join(chars)


def decode(art):
    """Return the capital letters, in reading order, in lowercase."""
    return "".join(c for c in art if c.isupper()).lower()


def missing_letters(text, words):
    """Letters the hidden words need that the text does not have at all."""
    return sorted(set(letters_only(words)) - set(letters_only(text)))


def render_png(art, path, size=20):
    """Draw the ASCII art in a small monospace font on white and save it as a PNG.
    Every letter uses the same font and weight, so the capitals are not highlighted.
    Bold puts more ink in each cell, so from a distance the cells blend into a solid shape."""
    font = ImageFont.truetype("consolab.ttf", size)  # Consolas Bold, a Windows monospace font
    char_w = font.getlength("M")
    line_h = round(char_w / CHAR_ASPECT)  # same ratio as load_grid, so shapes are not stretched
    lines = art.split("\n")
    margin = size * 2
    img = Image.new("L", (round(char_w * max(map(len, lines))) + 2 * margin,
                          line_h * len(lines) + 2 * margin), 255)
    draw = ImageDraw.Draw(img)
    for row, line in enumerate(lines):
        draw.text((margin, margin + row * line_h), line, font=font, fill=0)
    img.save(path)
    return img


# The path, in order. Each panel has its own shape, source text, hidden words, and citation.
PANELS = [
    {"name": "mesa", "make": make_mesa_image, "hidden": "who",
     "text": "to the telling which continues and through which they all live and we with them",
     "source": "Leslie Marmon Silko, Storyteller, p. 8 (dedication)"},
    {"name": "tower", "make": make_tower_image, "hidden": "decides",
     "text": "There was a house made of dawn. It was made of pollen and of rain, "
             "and the land was very old and everlasting. There were many colors on the hills, "
             "and the plain was bright with different-colored clays and sands.",
     "source": "N. Scott Momaday, House Made of Dawn, p. 1"},
    {"name": "road", "make": make_road_image, "hidden": "what counts",
     "text": "Vehicles pass through in droves, but no one looks, so we disappear, / "
             "hands intertwined, into the freedom of a shimmering anonymity.",
     "source": 'Billy-Ray Belcourt, "The Terrible Beauty of the Reserve," '
               "NDN Coping Mechanisms, p. 8"},
    {"name": "radio", "make": make_radio_image, "hidden": "as writing",
     "text": "We had only wanted to talk, to hear / any other voice to stay alive with. ... "
             "Sunday church singing / from the radio. Battery worn-down but the voices / "
             "talking backwards.",
     "source": 'Joy Harjo, "Call It Fear," She Had Some Horses, p. 13'},
]


def build_series(rng=None):
    """Render every panel in path order with its hidden words capitalized.
    Returns a list of dicts: name, art, source, hidden, decoded, ok, missing."""
    rng = rng or random.Random()  # a new random version every time
    series = []
    for panel in PANELS:
        art = render(load_grid(panel["make"](800, 400), 100), panel["text"])
        hidden_art = hide(art, panel["hidden"], rng)
        missing = missing_letters(panel["text"], panel["hidden"])
        if hidden_art is None:
            print(f"Warning: the {panel['name']} text cannot spell \"{panel['hidden']}\""
                  f" (missing: {', '.join(missing)}). Leaving it all lowercase.")
            hidden_art = art
        decoded = decode(hidden_art)
        series.append({"name": panel["name"], "art": hidden_art, "source": panel["source"],
                       "hidden": panel["hidden"], "decoded": decoded, "missing": missing,
                       "ok": decoded == "".join(letters_only(panel["hidden"]))})
    return series


def main():
    series = build_series()
    images = []
    for n, panel in enumerate(series, 1):
        with open(f"{n:02d}_{panel['name']}.txt", "w", encoding="utf-8") as f:
            f.write(panel["art"] + "\n")
        images.append(render_png(panel["art"], f"{n:02d}_{panel['name']}.png"))

    combined = "\n\n".join(panel["art"] for panel in series)
    with open("series.txt", "w", encoding="utf-8") as f:
        f.write(combined + "\n")

    # series.png: the four panels side by side, bottoms lined up so the ground lines meet.
    gap = 40
    strip = Image.new("L", (sum(im.width for im in images) + gap * (len(images) - 1),
                            max(im.height for im in images)), 255)
    x = 0
    for im in images:
        strip.paste(im, (x, strip.height - im.height))
        x += im.width + gap
    strip.save("series.png")

    print(combined)
    for n, panel in enumerate(series, 1):
        print(f"{n:02d} {panel['name']:<6} capitals spell: {panel['decoded'] or '-':<12}"
              f" {'OK' if panel['ok'] else 'NOT SPELLED'}")
    print("Hidden question:", " ".join(p["hidden"] for p in series) + "?")


if __name__ == "__main__":
    main()
