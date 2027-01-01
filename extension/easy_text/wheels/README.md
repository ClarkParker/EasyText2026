# Bundled wheels

| Wheel | Package | Licence | Source |
|---|---|---|---|
| `pyclipper-1.4.0-cp313-cp313-win_amd64.whl` | pyclipper 1.4.0 | MIT (the Clipper library inside it: Boost Software License 1.0) | https://pypi.org/project/pyclipper/1.4.0/ |
| `pyclipper-1.4.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | pyclipper 1.4.0 | MIT / BSL-1.0 | same |
| `pyclipper-1.4.0-cp313-cp313-macosx_10_13_universal2.whl` | pyclipper 1.4.0 | MIT / BSL-1.0 | same |

pyclipper (https://github.com/fonttools/pyclipper) offsets the glyph outlines for the levels (`levels.py`). The
wheels are the unchanged files from PyPI; Blender installs the one for its platform when the extension is
enabled (`wheels` in `blender_manifest.toml`).
