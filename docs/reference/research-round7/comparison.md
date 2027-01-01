# Research round 7: comparison across the buckets

Question (owner, local chat, 2027-01-01): a clean concept before more features. What has to be computed once
and shared, what is a single effect and what a system, what else is worth building, what do professionals need
for text and fonts, and could the opening of a cinema film be made with Easy Text? Result in
`docs/08-concept-upgrades.md` §3j. Six buckets by six workers on the cheap tier, each with at least ten opened
sources; the measurements in Blender 5.3.1 were made by the local session (`scripts/`).

## Buckets and counts

| Bucket | Report | Numbered sources | Distinct URLs |
|---|---|---|---|
| 1 film title pipeline, script to delivery | `bucket1_film_title_pipeline.md` | 11 | 15 |
| 2 data and interchange formats | `bucket2_data_and_interchange.md` | 21 | 21 |
| 3 professional typography | `bucket3_pro_typography.md` | 14 | 20 |
| 4 effect systems of other tools | `bucket4_effect_systems.md` | 15 | 20 |
| 5 Geometry Nodes performance | `bucket5_gn_performance.md` | 19 | 19 |
| 6 what else to build | `bucket6_what_else_to_build.md` | 10 | 10 |
| Total | | 90 | 105, none in two buckets, 20 known from rounds 1 to 6 |

## Duplicate check (owner's rule: search again when duplicates outnumber distinct hits)

20 of 105 URLs were in earlier rounds or in docs/08, no URL came back in two buckets: no second round. Pages
that refused automated fetches and are therefore snippet only: Netflix partner help (DCP, IMF, title safe), the
DCI specification, Adobe's After Effects help, Superhive and extensions.blender.org listings and reviews,
devtalk and Reddit threads, the Blender manual for USD, Alembic and glTF. Every report lists its own gaps.

## Where the buckets agree

- **One index and one weight per unit, computed once.** Bucket 4 (Cinema 4D Fields, Cavalry Behaviours, Houdini
  For-Each) and bucket 5 (Capture Attribute, instances before realize) give the same rule from two sides; bucket
  3 names Blender's Line and Word outputs as the units. Measured: §3j (a).
- **Word and line units are the gap named most often.** Buckets 3, 4 and 6.
- **The text has to stay linked to its data.** Bucket 1 (late name changes reach every card), bucket 2 (a table
  as the source, OTIO or an EDL for the time), bucket 6 (brand kits).
- **Pair kerning is missing in Blender.** Bucket 3 from the source of `vfont.cc`; confirmed by measurement.
- **Simulation effects need a cache.** Bucket 6 (dissolve, melt, shatter) and bucket 5 (Bake, simulation zone).

## Where they do not

- Title-safe margins: 80 %, 90 % and 3.5 % are all named (bucket 1). The tool lets the user set the margin.
- Whether the order of stacked weights matters: Cinema 4D says no for Add and Multiply, Cavalry says yes
  (bucket 4). The tool shows the order.
- fontTools' instancer: an older snippet says TrueType only, the opened page names CFF2 too (bucket 3).

## Spot checks by the local session (Blender 5.3.1 on the PC)

| Claim | From | Check | Result |
|---|---|---|---|
| String to Curves reads no kerning | bucket 3 | `spot_checks.py`: "AV" against "AA", Arial | confirmed, the second letter sits at 0.4889 in both |
| It outputs Line and Word | bucket 3 | `spot_checks.py` | confirmed: Curve Instances, Remainder, Line, Word, Pivot Point |
| A Switch skips the unused side only for single values | bucket 5 | `evaluation_rules.py`, `evaluation_rules_2.py` | confirmed: 1.2 against 124 ms with a plain switch, both sides with a condition per point |
| A field is computed again by every reader; Capture Attribute keeps it | bucket 5 (not found there) | `evaluation_rules.py` | measured: 8.3, 16.6, 8.8 ms |
| Instances of one geometry are processed once | bucket 5 | `glyph_reuse.py` | confirmed: 33 against 1.8 ms for 132 letters |
| A Bake node keeps the part that does not depend on the frame | bucket 5 | `bake_node.py` | confirmed: 55 against 0.1 ms per frame, the move behind it still plays |
| Cost of a group used twice, of a Repeat zone | bucket 5 (not found) | `evaluation_rules.py`, `spot_checks.py` | a group costs what its nodes cost; six rounds cost what six copies cost |
| What survives an export | bucket 2 (not found) | `export_check.py` | USD everything; Alembic no materials and attributes; glTF no motion |

## Not verified

Guild rules for the size and time of credits; the DCP and IMF pages; sales figures of text add-ons; whether
the GPL node packs named in bucket 5 can replace own maths; the cost of one Store Named Attribute; ProRes
output from Blender 5.3; libraries for Fountain, FDX, EBU STL and SCC; how other tools animate variable font
axes.

## Scripts

Run with Blender 5.3.1. `inventory.py` on the demo file (`blender -b assets/easytext_v3_demo.blend
--factory-startup --python inventory.py -- out.json`); `text_timing.py`, `text_timing_bevel.py` and
`export_check.py` in a profile with the add-on installed; the others with `--factory-startup`. `glyph_reuse.py`
and `spot_checks.py` load Arial from the Windows font folder.
