# Tribe Badge

Source of truth for Tribe Badge designs, templates, logos, placement app, scripts, docs and catalog.

## Structure
- `Designs/` apparel designs (transparent black/white + placement)
- `Templates/` hoodie/t-shirt mockup bases
- `Logo/` brand logos
- `App/` placement editor / mockup app
- `designs/desk-mats/` desk-mat manifest (print/topdown/hero files, hashes)
- `mockups/desk-mats/` desk-mat mockup manifest
- `scripts/shopify/` Shopify/Qikink/theme automation scripts
- `docs/` brand plan, supplier research, Instagram/Meta, trust audit, week plans
- `catalog/` product IDs and status

## Rules
- Repo = designs/templates/logos/app/scripts/docs/catalog. Shopify = live product state. Workspace = scratch.
- Transparent artwork only on white products. Logo small bottom-right, corner fade, no overlap, no reserved strip.
- Desk mats: 80x33cm, ₹999, Buy2 ₹1799, Buy3 ₹2499, free shipping/COD, delivery 5-10 days.
- Returns: damaged/wrong 7-day free replacement/refund; apparel free size replacement once, no return.
- Binary print/mockup files are large; manifest with SHA256 is tracked here. Push binaries via Git LFS/local git when adding new mats.
- No secrets/credentials in repo.
