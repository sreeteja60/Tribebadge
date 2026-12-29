
import customtkinter as ctk
from PIL import Image, ImageTk
from pathlib import Path
import json
from generate import generate_mockups
from color_detector import discover_templates
from design_manager import DesignManager

BASE = Path(__file__).resolve().parent.parent
PROFILE_PATH = BASE / "Profiles" / "tshirt.json"

# ---------- Configuration ----------
PREVIEW_WIDTH = 660
PREVIEW_HEIGHT = 850
HANDLE_SIZE = 8

# ---------- Load profile ----------
with open(PROFILE_PATH, "r") as f:
    profile = json.load(f)

placement = profile.get("placement", {
    "x": 0.5,
    "y": 0.35,
    "scale": 0.30
})


class PlacementEditor:

    def __init__(self):

        self.current_color = "Black"

        self.design_manager = DesignManager(BASE / "Designs")
        self.designs = self.design_manager.get_designs()

        if not self.designs:
            raise FileNotFoundError("No design folders found.")

        self.current_design = self.designs[0]

        self.app = ctk.CTk()
        self.app.title("TribeBadge Creative Studio")
        self.app.geometry("1200x930")

        self.build_ui()
        self.load_assets()
        self.redraw()

        self.app.mainloop()

    # ---------- UI ----------

    def build_ui(self):

        self.browser = ctk.CTkFrame(self.app, width=220)
        self.browser.pack(side="left", fill="y", padx=(20,10), pady=20)

        self.left = ctk.CTkFrame(self.app)
        self.left.pack(side="left", fill="both", expand=True, padx=(0,10), pady=20)

        self.right = ctk.CTkFrame(self.app, width=260)
        self.right.pack(side="right", fill="y", padx=(0,20), pady=20)

        ctk.CTkLabel(
            self.left,
            text="TribeBadge Creative Studio",
            font=("Segoe UI",28,"bold")
        ).pack(pady=(0,15))

        self.tab = ctk.CTkSegmentedButton(
            self.left,
            values=["Black","Blue","White"],
            command=self.change_color
        )

        self.tab.set("Black")
        self.tab.pack(pady=(0,20))

        self.canvas = ctk.CTkCanvas(
            self.left,
            width=PREVIEW_WIDTH,
            height=PREVIEW_HEIGHT,
            bg="#1b1b1b",
            highlightthickness=0
        )

        self.canvas.pack()

        # ---------- Right Panel ----------

        ctk.CTkLabel(
            self.right,
            text="Properties",
            font=("Segoe UI",22,"bold")
        ).pack(pady=20)

        self.scale_label = ctk.CTkLabel(self.right,text="")
        self.scale_label.pack()

        self.coord_label = ctk.CTkLabel(self.right,text="")
        self.coord_label.pack(pady=(0,20))

        ctk.CTkButton(
            self.right,
            text="Save Placement",
            command=self.save_profile,
            height=42
        ).pack(fill="x", padx=20)

        ctk.CTkButton(
            self.right,
            text="Generate All",
            command=self.generate_all,
            fg_color="#16A34A",
            hover_color="#15803D",
            height=42
        ).pack(fill="x", padx=20, pady=(12,0))

        self.status = ctk.CTkLabel(self.right,text="")
        self.status.pack(pady=20)

    # ---------- Assets ----------

    def load_assets(self):

        # ----------------------------
        # Automatically discover templates
        # ----------------------------
        template_dir = BASE / "Templates" / "Tshirt"

        templates = discover_templates(template_dir)

        if self.current_color not in templates:
            raise FileNotFoundError(
                f"No {self.current_color} template detected."
            )

        self.shirt = Image.open(
            templates[self.current_color]
        ).convert("RGBA")

        # ----------------------------
        # Automatically load first design
        # ----------------------------
        design_root = BASE / "Designs"

        pngs = sorted(design_root.rglob("*.png"))

        if not pngs:
            raise FileNotFoundError("No design PNG found inside Designs.")

        self.design_path = pngs[0]
        self.design = Image.open(self.design_path).convert("RGBA")

        bbox = self.design.getbbox()

        if bbox:
            self.design = self.design.crop(bbox)

        # ----------------------------
        # Preview sizing
        # ----------------------------
        self.ratio = min(
            PREVIEW_WIDTH/self.shirt.width,
            PREVIEW_HEIGHT/self.shirt.height
        )

        self.offset_x = (
            PREVIEW_WIDTH-self.shirt.width*self.ratio
        )/2

        self.offset_y = (
            PREVIEW_HEIGHT-self.shirt.height*self.ratio
        )/2

        self.shirt_preview = self.shirt.resize(
            (
                int(self.shirt.width*self.ratio),
                int(self.shirt.height*self.ratio)
            ),
            Image.LANCZOS
        )

        self.shirt_tk = ImageTk.PhotoImage(self.shirt_preview)

        if not hasattr(self,"placement_initialized"):
            self.center_x = placement["x"]
            self.center_y = placement["y"]
            self.scale = placement["scale"]
            self.placement_initialized = True

        self.dragging = False
        self.resizing = False
        self.active_handle = None
        self.handles = {}

        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.stop_drag)
        self.canvas.bind("<MouseWheel>", self.zoom)

    # ---------- Drawing ----------

    def redraw(self):

        self.canvas.delete("all")

        self.canvas.create_image(
            self.offset_x,
            self.offset_y,
            anchor="nw",
            image=self.shirt_tk
        )

        design_width = self.shirt.width*self.scale
        factor = design_width/self.design.width

        preview = self.design.resize(
            (
                int(self.design.width*factor*self.ratio),
                int(self.design.height*factor*self.ratio)
            ),
            Image.LANCZOS
        )

        self.design_tk = ImageTk.PhotoImage(preview)

        px = self.offset_x+self.center_x*self.shirt.width*self.ratio
        py = self.offset_y+self.center_y*self.shirt.height*self.ratio

        w = preview.width
        h = preview.height

        self.canvas.create_image(
            px,
            py,
            anchor="center",
            image=self.design_tk
        )

        # Bounding Box

        self.canvas.create_rectangle(
            px-w/2,
            py-h/2,
            px+w/2,
            py+h/2,
            outline="#2E86FF",
            width=2,
            dash=(6,4)
        )

        # Resize Handles

        self.handles = {
            "nw": (px-w/2, py-h/2),
            "ne": (px+w/2, py-h/2),
            "sw": (px-w/2, py+h/2),
            "se": (px+w/2, py+h/2)
        }

        for hx,hy in self.handles.values():

            self.canvas.create_rectangle(
                hx-HANDLE_SIZE,
                hy-HANDLE_SIZE,
                hx+HANDLE_SIZE,
                hy+HANDLE_SIZE,
                fill="white",
                outline="#2E86FF",
                width=2
            )

        # Guides

        self.canvas.create_line(
            PREVIEW_WIDTH/2,
            0,
            PREVIEW_WIDTH/2,
            PREVIEW_HEIGHT,
            fill="#2E86FF",
            dash=(2,4)
        )

        self.canvas.create_line(
            0,
            PREVIEW_HEIGHT/2,
            PREVIEW_WIDTH,
            PREVIEW_HEIGHT/2,
            fill="#2E86FF",
            dash=(2,4)
        )

        self.scale_label.configure(
            text=f"Scale: {self.scale:.3f}"
        )

        self.coord_label.configure(
            text=f"Center X: {self.center_x:.3f}\nCenter Y: {self.center_y:.3f}"
        )

    # ---------- Mouse ----------

    def start_drag(self,event):

        self.last_x = event.x
        self.last_y = event.y

        for name,(hx,hy) in self.handles.items():

            if abs(event.x-hx)<12 and abs(event.y-hy)<12:
                self.resizing=True
                self.active_handle=name
                return

        self.dragging=True

    def drag(self,event):

        dx = event.x-self.last_x
        dy = event.y-self.last_y

        if self.resizing:

            factor = 1+(dx+dy)/300
            self.scale *= factor
            self.scale = max(0.08,min(self.scale,0.60))

        elif self.dragging:

            self.center_x += dx/(self.shirt.width*self.ratio)
            self.center_y += dy/(self.shirt.height*self.ratio)

        self.last_x = event.x
        self.last_y = event.y

        self.redraw()

    def stop_drag(self,event):

        self.dragging=False
        self.resizing=False
        self.active_handle=None

    def zoom(self,event):

        if event.delta>0:
            self.scale*=1.05
        else:
            self.scale*=0.95

        self.scale=max(0.08,min(self.scale,0.60))

        self.redraw()

    # ---------- Color ----------

    def change_color(self,color):

        self.current_color=color

        self.load_assets()

        self.redraw()

    # ---------- Save ----------

    def save_profile(self):

        profile["placement"]={
            "x":self.center_x,
            "y":self.center_y,
            "scale":self.scale
        }

        with open(PROFILE_PATH,"w") as f:
            json.dump(profile,f,indent=4)

        global placement
        placement=profile["placement"]

        self.status.configure(text="✅ Placement saved!")

    # ---------- Generate ----------

    def generate_all(self):

        self.save_profile()

        self.status.configure(text="Generating mockups...")
        self.app.update()

        generate_mockups()

        self.status.configure(text="🎉 All mockups generated!")


PlacementEditor()