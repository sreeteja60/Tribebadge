import customtkinter as ctk
from PIL import Image, ImageTk
from pathlib import Path
import json

# -----------------------------
# Paths
# -----------------------------
BASE = Path(__file__).resolve().parent.parent

PROFILE = BASE / "Profiles" / "tshirt.json"
TEMPLATE = BASE / "Templates" / "Tshirt" / "Black.png"
DESIGN = BASE / "Designs" / "P0.05" / "P0.05_light.png"

# -----------------------------
# Load profile
# -----------------------------
with open(PROFILE, "r") as f:
    profile = json.load(f)

# -----------------------------
# Load images
# -----------------------------
shirt = Image.open(TEMPLATE).convert("RGBA")
design_original = Image.open(DESIGN).convert("RGBA")

# Remove transparent padding
bbox = design_original.getbbox()
design_original = design_original.crop(bbox)

# Canvas preview size
PREVIEW_W = 500
PREVIEW_H = int(shirt.height * PREVIEW_W / shirt.width)

ratio = PREVIEW_W / shirt.width

# -----------------------------
# Initial placement
# -----------------------------
if "placement" in profile:
    placement = profile["placement"]

    current_scale = placement["scale"]

    x = placement["x"] * shirt.width
    y = placement["y"] * shirt.height

else:
    width_pixels = profile["print_area"]["width"]

    current_scale = width_pixels / design_original.width

    x = profile["print_area"]["center_x"] - (design_original.width * current_scale) / 2
    y = profile["print_area"]["center_y"] - (design_original.height * current_scale) / 2

# -----------------------------
# UI
# -----------------------------
ctk.set_appearance_mode("dark")

app = ctk.CTk()
app.title("TribeBadge Placement Calibrator")
app.geometry("720x930")

title = ctk.CTkLabel(
    app,
    text="Placement Calibrator",
    font=("Segoe UI", 24, "bold")
)
title.pack(pady=(20,10))

canvas = ctk.CTkCanvas(
    app,
    width=PREVIEW_W,
    height=PREVIEW_H,
    bg="#2b2b2b",
    highlightthickness=0
)
canvas.pack()

shirt_preview = shirt.resize((PREVIEW_W, PREVIEW_H), Image.LANCZOS)
shirt_tk = ImageTk.PhotoImage(shirt_preview)

canvas.create_image(0,0,anchor="nw",image=shirt_tk)

# -----------------------------
# Design rendering
# -----------------------------
design_tk = None

item = canvas.create_image(0,0,anchor="nw")

def redraw():

    global design_tk

    preview = design_original.resize(
        (
            max(1,int(design_original.width*current_scale*ratio)),
            max(1,int(design_original.height*current_scale*ratio))
        ),
        Image.LANCZOS
    )

    design_tk = ImageTk.PhotoImage(preview)

    canvas.itemconfig(item,image=design_tk)

    canvas.coords(
        item,
        x*ratio,
        y*ratio
    )

    scale_label.configure(
        text=f"Scale: {current_scale:.2f}x"
    )

    coord_label.configure(
        text=f"X:{int(x)}   Y:{int(y)}"
    )



# -----------------------------
# Dragging
# -----------------------------
drag={"x":0,"y":0}

def start(event):

    drag["x"]=event.x
    drag["y"]=event.y

def move(event):

    global x,y

    dx=(event.x-drag["x"])/ratio
    dy=(event.y-drag["y"])/ratio

    x+=dx
    y+=dy

    drag["x"]=event.x
    drag["y"]=event.y

    redraw()

canvas.tag_bind(item,"<ButtonPress-1>",start)
canvas.tag_bind(item,"<B1-Motion>",move)

# -----------------------------
# Zoom
# -----------------------------
def zoom(event):

    global current_scale

    if event.delta>0:
        current_scale*=1.05
    else:
        current_scale*=0.95

    current_scale=max(0.10,min(current_scale,5.0))

    redraw()

canvas.bind("<MouseWheel>",zoom)

# -----------------------------
# Info Labels
# -----------------------------
scale_label=ctk.CTkLabel(app,text="")
scale_label.pack(pady=(15,0))

coord_label=ctk.CTkLabel(app,text="")
coord_label.pack()

# Draw for the first time (now labels exist)
redraw()

# -----------------------------
# Save
# -----------------------------
def save_profile():

    profile["placement"]={
        "x":x/shirt.width,
        "y":y/shirt.height,
        "scale":current_scale
    }

    with open(PROFILE,"w") as f:
        json.dump(profile,f,indent=4)

    status.configure(text="✅ Placement saved!")

save_btn=ctk.CTkButton(
    app,
    text="Save Placement",
    command=save_profile,
    width=220,
    height=42
)
save_btn.pack(pady=20)

status=ctk.CTkLabel(app,text="")
status.pack()

app.mainloop()