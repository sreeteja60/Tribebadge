from PIL import Image
from pathlib import Path


def _fabric_average(image_path):
    """Return the average RGB value from the lower-centre shirt fabric."""
    with Image.open(image_path).convert("RGB") as img:
        width, height = img.size
        crop = img.crop((
            int(width * 0.45), int(height * 0.62),
            int(width * 0.55), int(height * 0.72)
        ))
        pixels = list(crop.getdata())

    return tuple(sum(pixel[index] for pixel in pixels) / len(pixels) for index in range(3))

def detect_shirt_color(image_path):
    """
    Detects whether a shirt template is Black, White or Blue
    by sampling the lower-center fabric area.
    """

    r, g, b = _fabric_average(image_path)

    brightness = (r + g + b) / 3

    # White shirt
    if brightness > 200:
        return "White"

    # Coloured shirts.  These names are used in the editor tabs and outputs.
    if b > r + 20 and b > g + 10:
        return "Blue"

    if g > r + 15 and g > b + 10:
        return "Green"

    # Brown has a comparatively strong green component; maroon is red/purple.
    if r > g * 1.10 and g > b * 1.10:
        return "Brown"

    if r > g * 1.35 and r > b * 1.35:
        return "Maroon" if brightness < 130 else "Red"

    # Everything else becomes Black
    return "Black"


def required_artwork_type(image_path):
    """Return the artwork contrast needed by a shirt template."""
    red, green, blue = _fabric_average(image_path)
    brightness = (red + green + blue) / 3
    return "dark" if brightness > 175 else "light"


def discover_templates(template_dir):
    """
    Scans every PNG inside Templates/Tshirt and
    returns a dictionary like:
    {
        "Black": Path(...),
        "Blue": Path(...),
        "White": Path(...)
    }
    """

    templates = {}

    for file in Path(template_dir).glob("*.png"):
        color = detect_shirt_color(file)
        if color in templates:
            color = f"{color} ({file.stem})"
        templates[color] = file

    return templates


# Quick test
if __name__ == "__main__":

    folder = Path(__file__).resolve().parent.parent / "Templates" / "Tshirt"

    found = discover_templates(folder)

    print("\nDetected templates:\n")

    for color, path in found.items():
        print(f"{color} → {path.name}")
