# The ABassonic logo

| File | Use it |
|---|---|
| `ABassonic-logo-for-dark-backgrounds` | The name, on dark backgrounds |
| `ABassonic-logo-for-light-backgrounds` | The name, on white and near-white backgrounds |
| `ABassonic-symbol-for-dark-backgrounds` | The A symbol, on dark backgrounds |
| `ABassonic-symbol-for-light-backgrounds` | The A symbol, on white and near-white backgrounds |

Each comes as SVG (sharp at any size, the first choice) and PNG (the name 2400 px wide, the symbol 1024 × 1024 px), with
a transparent background. How to use them (colours, clear space, smallest size) is in [`DESIGN.md`](../DESIGN.md), under
"Logo".

The files are drawn by `tools/make_logo.py`. Don't edit them by hand. To see whether they still match the drawing, from
the root of this repo:

```sh
pip install -r requirements-logo.txt    # once, needs Python 3.12 or later
python3 tools/make_logo.py --check
```

## Not under the ISC licence

The ABassonic name and logo identify ABassonic's own products. They are **not** covered by this repo's ISC licence:
© 2026 ABassonic, all rights reserved. You may use the scripts here under the ISC licence, but not the name or the logo for
your own plugins.

The letters "assonic" are drawn from Barlow Medium (SIL Open Font License, `fonts/OFL-Barlow.txt`), which allows this.
