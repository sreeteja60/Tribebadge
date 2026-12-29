
from pathlib import Path
from PIL import Image
import json

from mockup_engine import MockupEngine
from color_detector import discover_templates, required_artwork_type
from placement_manager import PlacementManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_DIR = BASE / "Profiles"


# ---------------------------------
# Detect whether artwork is light/dark
# ---------------------------------
def detect_artwork_type(image_path):
    img = Image.open(image_path).convert("RGBA")

    visible = [
        p for p in img.getdata()
        if p[3] > 30
    ]

    if not visible:
        return "light"

    brightness = sum(
        0.299 * r +
        0.587 * g +
        0.114 * b
        for r, g, b, a in visible
    ) / len(visible)

    return "light" if brightness > 150 else "dark"


# ---------------------------------
# Generate mockups
# ---------------------------------
def generate_mockups(
    design_filter=None, design_file=None, shirt_color=None,
    template_type="Tshirt", artwork_overrides=None
):
    """Render one preview pair or all compatible outputs for one design folder."""

    profile_path = PROFILE_DIR / f"{template_type.lower()}.json"
    if profile_path.exists():
        with open(profile_path, encoding="utf-8") as file:
            profile = json.load(file)
    else:
        profile = {"color_rules": {}}

    engine = MockupEngine()
    placement_manager = PlacementManager()

    design_root = BASE / "Designs"

    selected_folder = None
    if design_filter is not None:
        selected_folder = Path(design_filter)
        if not selected_folder.is_absolute():
            selected_folder = design_root / selected_folder
        selected_folder = selected_folder.resolve()
        if selected_folder.parent != design_root.resolve() or not selected_folder.is_dir():
            raise FileNotFoundError(
                f"Design folder does not exist: {selected_folder}"
            )

    selected_artwork = None
    if design_file is not None:
        selected_artwork = Path(design_file).resolve()
        if not selected_artwork.is_file():
            raise FileNotFoundError(f"Design file does not exist: {selected_artwork}")
        if selected_folder is None:
            selected_folder = selected_artwork.parent
        if selected_artwork.parent != selected_folder:
            raise ValueError("The selected artwork must belong to the selected design folder.")

    normalized_overrides = {}
    for color, artwork_path in (artwork_overrides or {}).items():
        artwork_path = Path(artwork_path).resolve()
        if selected_folder is not None and artwork_path.parent != selected_folder:
            raise ValueError("An artwork override must belong to the selected design folder.")
        normalized_overrides[color] = artwork_path

    template_map = discover_templates(
        BASE / "Templates" / template_type
    )
    color_rules = {
        color: profile["color_rules"].get(
            color, required_artwork_type(template)
        )
        for color, template in template_map.items()
    }

    generated = []

    for design_file in design_root.rglob("*.png"):

        # Skip hidden/system files
        if design_file.name.startswith("."):
            continue

        # Generate Current must not match similarly named or nested folders.
        if selected_folder and design_file.parent.resolve() != selected_folder:
            continue

        if selected_artwork and design_file.resolve() != selected_artwork:
            continue

        # ---------------------------------
        # Load THIS DESIGN'S placement
        # ---------------------------------
        
        current = placement_manager.load(design_file.parent, template_type)

        artwork_type = detect_artwork_type(design_file)

        if shirt_color is not None:
            shirt_colors = [shirt_color]
        else:
            shirt_colors = [
                color for color, override in normalized_overrides.items()
                if override == design_file.resolve()
            ]
            shirt_colors.extend(
                color
                for color, rule in color_rules.items()
                if color not in normalized_overrides and rule == artwork_type
            )

        relative_folder = design_file.parent.relative_to(
            design_root
        )

        output_folder = BASE / "Output" / template_type / relative_folder
        output_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        for color in shirt_colors:

            template = template_map.get(color)

            if template is None:
                print(f"⚠ No {color} template found.")
                continue

            output_file = output_folder / (
                f"{design_file.stem}_{color}.png"
            )

            engine.render(
                template,
                design_file,
                output_file,
                placement=current
            )

            generated.append(output_file)

            print(
                f"✓ {relative_folder}/{output_file.name}"
            )

    print(f"\n🎉 Generated {len(generated)} mockups.")

    return generated
