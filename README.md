# TribeBadge Mockup Factory

A small Python desktop app for generating product mockups from artwork in `Designs/` and product images in `Templates/`.

## Setup

Use Python 3.10 or newer. From the project folder, create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

## Run

From the project folder:

```powershell
py App\App.py
```

Generated mockups are written under `Output/`. Git ignores those generated images so the repository stays manageable. The Printrove catalog snapshot is kept under version control.

## Printrove credentials

The optional Printrove integration reads credentials from `TRIBEBADGE_PRINTROVE_EMAIL` and `TRIBEBADGE_PRINTROVE_PASSWORD`. Set them in your local shell; do not commit credentials or `.env` files.

## Git setup

The source, artwork, templates, profiles, and design placement JSON files are intended to be tracked. After installing Git, initialize and make the first commit from this folder:

```powershell
git init
git add .
git status
git commit -m "Initial project import"
```

Review `git status` before committing. If you host this on GitHub, create an empty repository there, then connect it and push:

```powershell
git branch -M main
git remote add origin <your-repository-url>
git push -u origin main
```
