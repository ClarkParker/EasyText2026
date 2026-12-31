"""The bundled material library: selection, index and credits agree; every source ships its licence."""

import csv
import json
from pathlib import Path

MATERIALS = Path(__file__).resolve().parents[1] / "assets" / "materials"


def _index() -> list[dict]:
    return json.loads((MATERIALS / "library.json").read_text(encoding="utf-8"))["materials"]


def test_selection_index_and_credits_name_the_same_materials():
    with (MATERIALS / "selection.csv").open(encoding="utf-8-sig", newline="") as handle:
        selected = [row["name"] for row in csv.DictReader(handle)]
    rows = [line for line in (MATERIALS / "CREDITS.md").read_text(encoding="utf-8").splitlines() if line[:1] == "|"]
    credited = [row.split("|")[1].strip() for row in rows[2:]]  # after the header and its rule
    assert selected
    assert [entry["name"] for entry in _index()] == selected
    assert credited == selected


def test_every_toolset_has_its_licence():
    for toolset in {entry["toolset"] for entry in _index()}:
        folder = MATERIALS / "licenses" / toolset
        assert folder.is_dir() and any(path.is_file() for path in folder.iterdir()), toolset


def test_every_entry_has_category_and_licence():
    for entry in _index():
        assert entry["category"] and entry["licence"], entry["name"]
