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
    """Draw a lattice radio tower: two tapering legs, cross braces, and a mast."""
    img = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(img)
    w, h = width, height
    ground, top = int(h * 0.85), int(h * 0.18)
    thick = w // 60  # lines must be thick enough to survive shrinking to a grid

    def leg_x(side, y):  # x of a leg at height y; side is -1 (left) or +1 (right)
        t = (ground - y) / (ground - top)
        return w * (0.5 + side * (0.10 - 0.06 * t))

    draw.line([(leg_x(-1, ground), ground), (leg_x(-1, top), top)], fill=0, width=thick)
    draw.line([(leg_x(1, ground), ground), (leg_x(1, top), top)], fill=0, width=thick)

    levels = [ground - (ground - top) * k / 4 for k in range(5)]
    for y in levels:  # horizontal bars
        draw.line([(leg_x(-1, y), y), (leg_x(1, y), y)], fill=0, width=thick)
    for y1, y2 in zip(levels, levels[1:]):  # an X between each pair of bars
        draw.line([(leg_x(-1, y1), y1), (leg_x(1, y2), y2)], fill=0, width=thick)
        draw.line([(leg_x(1, y1), y1), (leg_x(-1, y2), y2)], fill=0, width=thick)

    draw.line([(w * 0.5, top), (w * 0.5, h * 0.03)], fill=0, width=thick)  # mast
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


# The path, in order. The number in each output file name comes from this order.
PANELS = [("mesa", make_mesa_image), ("tower", make_tower_image),
          ("road", make_road_image), ("radio", make_radio_image)]


CHAR_ASPECT = 0.55  # a character cell's width / height (Consolas is about 0.55)


def load_grid(image, width):
    """Shrink the image to `width` columns and return rows of True (dark) / False (light)."""
    height = round(image.height / image.width * width * CHAR_ASPECT)
    small = image.convert("L").resize((width, height))
    return [[small.getpixel((x, y)) < 128 for x in range(width)] for y in range(height)]


def text_to_bits(message):
    """Turn text into a string of '0'/'1', 8 bits per byte."""
    return "".join(format(byte, "08b") for byte in message.encode("utf-8"))


def bits_to_text(bits):
    """Turn a string of '0'/'1' back into text."""
    data = bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))
    return data.decode("utf-8")


HEADER_BITS = 16  # the first 16 dark cells store how many message bits follow


def spread_bits(bits, cells):
    """Give every dark cell in the series a bit: the length header first, then the
    message bits spaced evenly across the remaining cells, and '0' everywhere else."""
    step = max((cells - HEADER_BITS) // len(bits), 1)
    out = ["0"] * max(cells, HEADER_BITS + len(bits) * step)
    out[:HEADER_BITS] = format(len(bits), f"0{HEADER_BITS}b")
    for k, bit in enumerate(bits):
        out[HEADER_BITS + k * step] = bit
    return "".join(out)


def render(grid, text, bits, start=0):
    """Build one panel. Dark cells take dedication letters and one bit each (uppercase = 1).
    `start` is how many dark cells earlier panels used, so letters and bits carry on."""
    letters = text.replace(" ", "")
    i = start
    lines = []
    for row in grid:
        line = ""
        for dark in row:
            if not dark:
                line += " "
                continue
            letter = letters[i % len(letters)]  # the dedication repeats: the telling continues
            bit = bits[i] if i < len(bits) else "0"
            line += letter.upper() if bit == "1" else letter.lower()
            i += 1
        lines.append(line.rstrip())
    return "\n".join(lines).strip("\n")  # drop empty rows above and below the shape


def decode(art):
    """Read the case of each letter back into bits and return the hidden message."""
    bits = "".join("1" if c.isupper() else "0" for c in art if c.isalpha())
    length = int(bits[:HEADER_BITS], 2)
    step = max((len(bits) - HEADER_BITS) // length, 1)  # same spacing spread_bits used
    return bits_to_text(bits[HEADER_BITS::step][:length])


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


DEDICATION = "to the telling which continues and through which they all live and we with them"
SECRET = "The boxes held the objects. The story stayed with the people."


def build_series():
    """Render every panel in path order and return a list of (name, art)."""
    grids = [(name, load_grid(make(800, 400), 100)) for name, make in PANELS]
    cells = sum(sum(row.count(True) for row in grid) for _, grid in grids)
    bits = text_to_bits(SECRET)
    needed = HEADER_BITS + len(bits)
    if cells < needed:
        print(f"Warning: the panels have {cells} dark cells but the message needs {needed}.")

    all_bits = spread_bits(bits, cells)
    series, start = [], 0
    for name, grid in grids:
        series.append((name, render(grid, DEDICATION, all_bits, start)))
        start += sum(row.count(True) for row in grid)
    print(f"Dark cells: {cells}, bits needed: {needed}")
    return series


def main():
    series = build_series()
    images = []
    for n, (name, art) in enumerate(series, 1):
        with open(f"{n:02d}_{name}.txt", "w", encoding="utf-8") as f:
            f.write(art + "\n")
        images.append(render_png(art, f"{n:02d}_{name}.png"))

    combined = "\n\n".join(art for _, art in series)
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
    print("Decode check:", "OK" if decode(combined) == SECRET else "FAILED")


if __name__ == "__main__":
    main()
