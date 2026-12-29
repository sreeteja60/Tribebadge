
from PIL import Image
from pathlib import Path


class MockupEngine:

    def render(
        self,
        template_path,
        design_path,
        output_path,
        placement=None
    ):

        template = Image.open(template_path).convert("RGBA")
        design = Image.open(design_path).convert("RGBA")

        # Remove transparent padding
        bbox = design.getbbox()
        if bbox:
            design = design.crop(bbox)

        if placement is None:
            raise ValueError("A design-specific placement is required to render a mockup.")

        target_width = int(
            template.width * placement["scale"]
        )

        scale = target_width / design.width

        design = design.resize(
            (
                int(design.width * scale),
                int(design.height * scale)
            ),
            Image.LANCZOS
        )

        center_x = int(
            template.width * placement["x"]
        )

        center_y = int(
            template.height * placement["y"]
        )

        x = center_x - design.width // 2
        y = center_y - design.height // 2

        result = template.copy()
        result.alpha_composite(design, (x, y))

        Path(output_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        result.save(output_path)

        print(f"Generated: {output_path}")
