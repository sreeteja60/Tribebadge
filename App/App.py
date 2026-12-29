
import customtkinter as ctk
from generate import generate_mockups

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("TribeBadge Mockup Factory")
app.geometry("700x500")

title = ctk.CTkLabel(
    app,
    text="TribeBadge Mockup Factory",
    font=("Segoe UI", 24, "bold")
)
title.pack(pady=30)

status = ctk.CTkLabel(
    app,
    text="Ready to generate mockups."
)
status.pack(pady=10)


def run_generation():
    try:
        generate_mockups()
        status.configure(text="✅ Mockups generated successfully!")
    except Exception as e:
        status.configure(text="❌ Error generating mockups")
        print(e)


button = ctk.CTkButton(
    app,
    text="Generate Mockups",
    command=run_generation,
    width=220,
    height=45
)
button.pack(pady=20)

app.mainloop()