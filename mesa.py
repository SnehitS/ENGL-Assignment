import random
from PIL import Image, ImageDraw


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


def load_grid(image, width):
    """Shrink the image to `width` columns and return rows of True (dark) / False (light)."""
    char_aspect = 0.5  # a text character is about twice as tall as it is wide
    height = round(image.height / image.width * width * char_aspect)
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


def render(grid, text, bits):
    """Build the ASCII art: dark cells get dedication letters, case carries the bits."""
    letters = text.replace(" ", "")
    payload = format(len(bits), f"0{HEADER_BITS}b") + bits
    i = 0  # counts dark cells filled so far
    lines = []
    for row in grid:
        line = ""
        for dark in row:
            if not dark:
                line += " "
                continue
            letter = letters[i % len(letters)]  # the dedication repeats: the telling continues
            bit = payload[i] if i < len(payload) else "0"  # extra cells are lowercase
            line += letter.upper() if bit == "1" else letter.lower()
            i += 1
        lines.append(line.rstrip())
    return "\n".join(lines)


def decode(art):
    """Read the case of each letter back into bits and return the hidden message."""
    bits = "".join("1" if c.isupper() else "0" for c in art if c.isalpha())
    length = int(bits[:HEADER_BITS], 2)
    return bits_to_text(bits[HEADER_BITS:HEADER_BITS + length])


DEDICATION = "to the telling which continues and through which they all live and we with them"
SECRET = "The boxes held the objects. The story stayed with the people."


def main():
    grid = load_grid(make_mesa_image(800, 400), 100)
    bits = text_to_bits(SECRET)

    dark_cells = sum(row.count(True) for row in grid)
    needed = HEADER_BITS + len(bits)
    if dark_cells < needed:
        print(f"Warning: the mesa has {dark_cells} dark cells but the message needs {needed}.")

    art = render(grid, DEDICATION, bits)
    with open("mesa_art.txt", "w", encoding="utf-8") as f:
        f.write(art + "\n")
    print(art)

    print(f"\nDark cells: {dark_cells}, bits needed: {needed}")
    print("Decode check:", "OK" if decode(art) == SECRET else "FAILED")


if __name__ == "__main__":
    main()
