"""Run modules of easytext_build inside a Blender, for a computer without Python and the bpy wheel.

Blender 5.3 brings Python 3.13 and bpy; nodebpy and pyclipper are missing. Install them once into dist/build-deps-53
(git-ignored) with Blender's own Python, then build, check and package from the repository root:

    <blender>/5.3/python/bin/python -m pip install --no-deps --target dist/build-deps-53 \
        nodebpy==530.0.3 pyclipper==1.4.0
    blender -b --factory-startup --python tools/blender_run.py -- build smoke verify
    blender --factory-startup -p 60 60 1920 1080 --python tools/blender_run.py -- demo_ui   (needs a window)
    blender -b --factory-startup --python tools/blender_run.py -- package

Every module's exit code is printed, and Blender ends with exit code 1 if one of them failed. A build without
nodebpy would silently use the simple fallback layout inside the pipeline groups, so its absence is reported
before anything runs.
"""

import importlib
import pathlib
import sys
import traceback

import bpy

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "dist" / "build-deps-53")]

modules = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
print(f"[run] Blender {bpy.app.version_string}")
try:
    from nodebpy.layout import api  # noqa: F401

    print("[run] nodebpy layout available")
except ImportError as exc:
    print(f"[run] nodebpy NOT available ({exc}): the pipeline groups get the fallback layout")

failed = []
for name in modules:
    try:
        code = importlib.import_module(f"easytext_build.{name}").main()
    except SystemExit as exc:
        code = exc.code
    except Exception:
        traceback.print_exc()
        code = "FAILED"
    print(f"[run] {name}: exit {code}")
    if code not in (0, None):
        failed.append(name)

if failed:  # only then: a module that opens a window (demo_ui) keeps running after this script
    print(f"[run] FAILED: {', '.join(failed)}")
    sys.exit(1)
