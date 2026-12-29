# Full upgraded placement_editor.py
# TribeBadge Creative Studio V2.0
# (Generated from the latest working version with Design Browser)

import customtkinter as ctk
from PIL import Image, ImageTk
from pathlib import Path
import json
from generate import generate_mockups, detect_artwork_type
from color_detector import discover_templates, required_artwork_type
from design_manager import DesignManager
from placement_manager import PlacementManager
from printrove_client import PrintroveError, load_catalog, test_connection

BASE = Path(__file__).resolve().parent.parent
PREVIEW_WIDTH = 660
PREVIEW_HEIGHT = 850
HANDLE_SIZE = 8

def profile_color_rules(template_type):
    profile_path = BASE / "Profiles" / f"{template_type.lower()}.json"
    if not profile_path.exists():
        return {}
    with open(profile_path, encoding="utf-8") as profile_file:
        return json.load(profile_file).get("color_rules", {})

class PlacementEditor:
    def __init__(self):
        self.template_types = sorted(
            folder.name for folder in (BASE / "Templates").iterdir()
            if folder.is_dir() and list(folder.glob("*.png"))
        )
        if not self.template_types:
            raise FileNotFoundError("No template folders found.")
        self.current_template_type = (
            "Tshirt" if "Tshirt" in self.template_types else self.template_types[0]
        )
        self.shirt_cache = {}
        self.design_cache = {}
        self.artwork_type_cache = {}
        self.artwork_selections = {}
        self.preview_cache_key = None
        self.design_manager=DesignManager(BASE/"Designs")
        self.designs=self.design_manager.get_designs()
        if not self.designs:
            raise FileNotFoundError("No design folders found.")
        self.current_design=self.designs[0]
        self.placement_manager = PlacementManager()

        self.app=ctk.CTk()
        self.app.title("TribeBadge Creative Studio")
        self.app.geometry("1450x930")

        self.configure_template_type(self.current_template_type)
        self.build_ui()
        self.load_assets()
        self.redraw()
        self.highlight_selected_design()
        self.app.mainloop()

    def build_ui(self):
        self.browser=ctk.CTkFrame(self.app,width=220)
        self.browser.pack(side="left",fill="y",padx=(20,10),pady=20)

        self.left=ctk.CTkFrame(self.app)
        self.left.pack(side="left",fill="both",expand=True,padx=(0,10),pady=20)

        self.right=ctk.CTkFrame(self.app,width=260)
        self.right.pack(side="right",fill="y",padx=(0,20),pady=20)

        ctk.CTkLabel(self.browser,text="Template Type",font=("Segoe UI",20,"bold")).pack(pady=(15,6))
        self.template_selector=ctk.CTkOptionMenu(
            self.browser, values=self.template_types,
            command=self.change_template_type
        )
        self.template_selector.set(self.current_template_type)
        self.template_selector.pack(fill="x",padx=10,pady=(0,14))
        ctk.CTkLabel(self.browser,text="Design Browser",font=("Segoe UI",20,"bold")).pack(pady=(0,10))
        self.design_buttons={}
        for design in self.designs:
            btn=ctk.CTkButton(
                self.browser,text=f"📁 {design['name']}",anchor="w",
                fg_color="transparent",text_color=("black","white"),
                hover_color=("gray85","gray25"),
                command=lambda d=design:self.change_design(d))
            btn.pack(fill="x",padx=10,pady=4)
            self.design_buttons[design["name"]]=btn

        ctk.CTkLabel(self.left,text="TribeBadge Creative Studio",font=("Segoe UI",28,"bold")).pack(pady=(0,15))
        self.tab=ctk.CTkSegmentedButton(self.left,values=list(self.templates),command=self.change_color)
        self.tab.set(self.current_color)
        self.tab.pack(pady=(0,20))

        ctk.CTkLabel(self.left,text="Artwork Variant").pack(pady=(0,4))
        self.artwork_selector=ctk.CTkOptionMenu(
            self.left, values=["Loading artwork..."], command=self.change_artwork
        )
        self.artwork_selector.pack(pady=(0,14))

        self.canvas=ctk.CTkCanvas(self.left,width=PREVIEW_WIDTH,height=PREVIEW_HEIGHT,bg="#1b1b1b",highlightthickness=0)
        self.canvas.pack()

        ctk.CTkLabel(self.right,text="Properties",font=("Segoe UI",22,"bold")).pack(pady=20)
        self.current_design_label=ctk.CTkLabel(self.right,text=f"Design: {self.current_design['name']}",wraplength=200)
        self.current_design_label.pack(pady=(0,10))
        self.scale_label=ctk.CTkLabel(self.right,text="")
        self.scale_label.pack()
        self.coord_label=ctk.CTkLabel(self.right,text="")
        self.coord_label.pack(pady=(0,20))

        ctk.CTkButton(self.right,text="Save Placement",command=self.save_placement,height=42).pack(fill="x",padx=20)
        ctk.CTkButton(self.right,text="Generate Current",command=self.generate_current,
                      fg_color="#2563EB",hover_color="#1D4ED8",height=42).pack(fill="x",padx=20,pady=(12,0))
        ctk.CTkButton(self.right,text="Generate All Templates",command=self.generate_all,
                      fg_color="#16A34A",hover_color="#15803D",height=42).pack(fill="x",padx=20,pady=(12,0))
        ctk.CTkButton(self.right,text="Test Printrove Connection",command=self.test_printrove_connection,
                      height=38).pack(fill="x",padx=20,pady=(12,0))
        ctk.CTkButton(self.right,text="Load Printrove Catalog",command=self.load_printrove_catalog,
                      height=38).pack(fill="x",padx=20,pady=(12,0))
        self.status=ctk.CTkLabel(self.right,text="")
        self.status.pack(pady=20)

    def configure_template_type(self, template_type):
        self.current_template_type = template_type
        self.templates = discover_templates(BASE / "Templates" / template_type)
        if not self.templates:
            raise FileNotFoundError(f"No PNG templates found for {template_type}.")
        saved_rules = profile_color_rules(template_type)
        self.color_rules = {
            color: saved_rules.get(color, required_artwork_type(template))
            for color, template in self.templates.items()
        }
        self.current_color = "Black" if "Black" in self.templates else next(iter(self.templates))

    def highlight_selected_design(self):
        for name,btn in self.design_buttons.items():
            if name==self.current_design["name"]:
                btn.configure(fg_color="#2563EB",text_color="white")
            else:
                btn.configure(fg_color="transparent",text_color=("black","white"))

    def load_assets(self, load_placement=True, select_compatible=True):
        cache_key = (self.current_template_type, self.current_color)
        if cache_key not in self.shirt_cache:
            with Image.open(self.templates[self.current_color]).convert("RGBA") as shirt:
                shirt = shirt.copy()
            ratio=min(PREVIEW_WIDTH/shirt.width,PREVIEW_HEIGHT/shirt.height)
            shirt_preview=shirt.resize((int(shirt.width*ratio),int(shirt.height*ratio)),Image.LANCZOS)
            self.shirt_cache[cache_key] = (
                shirt, ratio,
                (PREVIEW_WIDTH-shirt.width*ratio)/2,
                (PREVIEW_HEIGHT-shirt.height*ratio)/2,
                ImageTk.PhotoImage(shirt_preview)
            )

        self.shirt, self.ratio, self.offset_x, self.offset_y, self.shirt_tk = self.shirt_cache[cache_key]
        self.artwork_options = {
            design_file.name: design_file
            for design_file in self.current_design["files"]
        }
        self.artwork_selector.configure(values=list(self.artwork_options))

        required_artwork_type = self.color_rules[self.current_color]
        selection_key = self._selection_key()
        saved_artwork = self.artwork_selections.get(selection_key)
        if saved_artwork not in self.current_design["files"]:
            saved_artwork = None
        if select_compatible and saved_artwork is not None:
            self.design_path = saved_artwork
        elif select_compatible or getattr(self, "design_path", None) not in self.current_design["files"]:
            self.design_path = next(
                (
                    design_file
                    for design_file in self.current_design["files"]
                    if self._artwork_type(design_file) == required_artwork_type
                ),
                None
            )
        if self.design_path is None:
            raise FileNotFoundError(
                f"No {required_artwork_type} artwork is available for "
                f"{self.current_design['name']} on a {self.current_color} shirt."
            )
        self.artwork_selections[selection_key] = self.design_path
        self.artwork_selector.set(self.design_path.name)
        if self.design_path not in self.design_cache:
            with Image.open(self.design_path).convert("RGBA") as design:
                bbox=design.getbbox()
                self.design_cache[self.design_path] = (design.crop(bbox) if bbox else design).copy()
        self.design = self.design_cache[self.design_path]
        self.preview_cache_key = None

        if load_placement:
            current = self.placement_manager.load(
                self.current_design["folder"], self.current_template_type
            )
            self.center_x = current["x"]
            self.center_y = current["y"]
            self.scale = current["scale"]

        self.dragging=False; self.resizing=False; self.handles={}
        self.canvas.bind("<ButtonPress-1>",self.start_drag)
        self.canvas.bind("<B1-Motion>",self.drag)
        self.canvas.bind("<ButtonRelease-1>",self.stop_drag)
        self.canvas.bind("<MouseWheel>",self.zoom)

    def _artwork_type(self, design_file):
        if design_file not in self.artwork_type_cache:
            self.artwork_type_cache[design_file] = detect_artwork_type(design_file)
        return self.artwork_type_cache[design_file]

    def _selection_key(self):
        return (
            self.current_design["folder"].resolve(),
            self.current_template_type,
            self.current_color
        )

    def redraw(self):
        self.canvas.delete("all")
        self.canvas.create_image(self.offset_x,self.offset_y,anchor="nw",image=self.shirt_tk)
        factor=(self.shirt.width*self.scale)/self.design.width
        preview_size=(int(self.design.width*factor*self.ratio),int(self.design.height*factor*self.ratio))
        preview_key=(self.design_path, preview_size)
        if preview_key != self.preview_cache_key:
            preview=self.design.resize(preview_size,Image.LANCZOS)
            self.design_tk=ImageTk.PhotoImage(preview)
            self.preview_cache_key=preview_key
        px=self.offset_x+self.center_x*self.shirt.width*self.ratio
        py=self.offset_y+self.center_y*self.shirt.height*self.ratio
        w,h=preview_size
        self.canvas.create_image(px,py,anchor="center",image=self.design_tk)
        self.canvas.create_rectangle(px-w/2,py-h/2,px+w/2,py+h/2,outline="#2E86FF",width=2,dash=(6,4))
        self.handles={"nw":(px-w/2,py-h/2),"ne":(px+w/2,py-h/2),"sw":(px-w/2,py+h/2),"se":(px+w/2,py+h/2)}
        for hx,hy in self.handles.values():
            self.canvas.create_rectangle(hx-HANDLE_SIZE,hy-HANDLE_SIZE,hx+HANDLE_SIZE,hy+HANDLE_SIZE,fill="white",outline="#2E86FF",width=2)
        self.canvas.create_line(PREVIEW_WIDTH/2,0,PREVIEW_WIDTH/2,PREVIEW_HEIGHT,fill="#2E86FF",dash=(2,4))
        self.canvas.create_line(0,PREVIEW_HEIGHT/2,PREVIEW_WIDTH,PREVIEW_HEIGHT/2,fill="#2E86FF",dash=(2,4))
        self.scale_label.configure(text=f"Scale: {self.scale:.3f}")
        self.coord_label.configure(text=f"Center X: {self.center_x:.3f}\nCenter Y: {self.center_y:.3f}")

    def start_drag(self,event):
        self.last_x,self.last_y=event.x,event.y
        for hx,hy in self.handles.values():
            if abs(event.x-hx)<12 and abs(event.y-hy)<12:
                self.resizing=True; return
        self.dragging=True

    def drag(self,event):
        dx,dy=event.x-self.last_x,event.y-self.last_y
        if self.resizing:
            self.scale=max(0.08,min(self.scale*(1+(dx+dy)/300),0.60))
        elif self.dragging:
            self.center_x+=dx/(self.shirt.width*self.ratio); self.center_y+=dy/(self.shirt.height*self.ratio)
        self.last_x,self.last_y=event.x,event.y
        self.redraw()

    def stop_drag(self,event):
        self.dragging=False; self.resizing=False

    def zoom(self,event):
        self.scale*=1.05 if event.delta>0 else 0.95
        self.scale=max(0.08,min(self.scale,0.60)); self.redraw()

    def change_color(self,color):
        self.current_color=color; self.load_assets(load_placement=False); self.redraw()
        self.status.configure(text=f"Preview: {self.design_path.name} on {color}")

    def change_artwork(self, artwork_name):
        self.design_path = self.artwork_options[artwork_name]
        self.artwork_selections[self._selection_key()] = self.design_path
        self.load_assets(load_placement=False, select_compatible=False)
        self.redraw()
        self.status.configure(text=f"Preview: {self.design_path.name} on {self.current_color}")

    def change_template_type(self, template_type):
        self.save_placement()
        self.configure_template_type(template_type)
        self.tab.configure(values=list(self.templates))
        self.tab.set(self.current_color)
        self.load_assets()
        self.redraw()
        self.status.configure(text=f"Selected template type: {template_type}")

    def change_design(self,design):
        self.current_design=design
        self.current_design_label.configure(text=f"Design: {design['name']}")
        self.load_assets(); self.redraw(); self.highlight_selected_design()
        self.status.configure(text=f"Selected: {design['name']} ({self.design_path.name})")

    def save_placement(self):

        current = {
            "x": self.center_x,
            "y": self.center_y,
            "scale": self.scale
        }

        self.placement_manager.save(
            self.current_design["folder"], current, self.current_template_type
        )

        self.status.configure(
            text=f"Saved: {self.placement_manager.placement_file(self.current_design['folder'], self.current_template_type).name}"
        )

    def test_printrove_connection(self):
        self.status.configure(text="Testing Printrove connection...")
        self.app.update()
        try:
            category_count = test_connection()
        except PrintroveError as error:
            self.status.configure(text=f"Printrove: {error}")
            return
        self.status.configure(text=f"Printrove connected ({category_count} categories found)")

    def load_printrove_catalog(self):
        self.status.configure(text="Loading Printrove catalog...")
        self.app.update()
        output_path = BASE / "Output" / "Printrove" / "printrove_catalog.json"
        try:
            category_count, saved_path = load_catalog(output_path)
        except PrintroveError as error:
            self.status.configure(text=f"Printrove: {error}")
            return
        self.status.configure(
            text=f"Catalog saved ({category_count} categories): {saved_path.name}"
        )

    def generate_current(self):
        self.save_placement(); self.status.configure(text=f"Generating {self.current_design['name']}..."); self.app.update()
        generate_mockups(
            design_filter=self.current_design["folder"],
            design_file=self.design_path,
            shirt_color=self.current_color,
            template_type=self.current_template_type
        )
        self.status.configure(text=f"🎉 Generated {self.current_design['name']}!")

    def generate_all(self):
        self.save_placement(); self.status.configure(text=f"Generating all {self.current_template_type} templates..."); self.app.update()
        artwork_overrides = {
            color: artwork_path
            for (folder, template_type, color), artwork_path in self.artwork_selections.items()
            if folder == self.current_design["folder"].resolve()
            and template_type == self.current_template_type
        }
        generate_mockups(
            design_filter=self.current_design["folder"],
            template_type=self.current_template_type,
            artwork_overrides=artwork_overrides
        )
        self.status.configure(text=f"All {self.current_design['name']} mockups generated!")

PlacementEditor()
