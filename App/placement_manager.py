from pathlib import Path
import json

DEFAULT = {
    "x": 0.5,
    "y": 0.35,
    "scale": 0.30
}

class PlacementManager:

    def __init__(self):
        pass

    def placement_file(self, design_folder, template_type="Tshirt"):
        """Keep placement independent for every design/product combination."""
        if template_type.lower() == "tshirt":
            return Path(design_folder) / "placement.json"
        return Path(design_folder) / f"placement_{template_type.lower()}.json"

    def load(self, design_folder, template_type="Tshirt"):
        file = self.placement_file(design_folder, template_type)
        if file.exists():

            with open(file, encoding="utf-8") as f:
                placement = json.load(f)
            if all(key in placement for key in DEFAULT):
                return placement

        return DEFAULT.copy()

    def save(self, design_folder, placement, template_type="Tshirt"):
        folder = Path(design_folder)
        if not folder.is_dir():
            raise FileNotFoundError(f"Design folder does not exist: {folder}")

        file = self.placement_file(folder, template_type)
        saved_placement = {key: float(placement[key]) for key in DEFAULT}
        with open(file, "w", encoding="utf-8") as f:
            json.dump(saved_placement, f, indent=4)
