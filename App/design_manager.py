from pathlib import Path

class DesignManager:

    def __init__(self, design_root):
        self.design_root = Path(design_root)

    def get_designs(self):
        designs = []

        for folder in sorted(self.design_root.iterdir()):

            if not folder.is_dir():
                continue

            pngs = sorted(folder.glob("*.png"))

            if not pngs:
                continue

            preview = pngs[0]

            designs.append({
                "name": folder.name,
                "folder": folder,
                "preview": preview,
                "files": pngs
            })

        return designs