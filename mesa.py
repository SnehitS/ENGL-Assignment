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


if __name__ == "__main__":
    make_mesa_image(400, 200).show()
