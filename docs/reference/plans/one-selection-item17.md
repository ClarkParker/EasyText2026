<!-- Written in order 28 (c) on branch claude/cloud-core-library, 2027-01-01, from the files named inside; a plan only: no build before docs/08 §4 item 19 is decided. -->

# Plan C: one "which letters" answer (`.ET Select`) for layers and animation (docs/08 §4 item 17), plan only

## 0. Findings that change the proposal
- `.ET Select` (`src/easytext_build/groups/et_select.py`) has 15 inputs; the step is **N / Shift** and the share is **Share** (there is no Offset or Probability).
- The concept's "8 × 7 + 10 out, 8 × 15 in" counts correctly on the way out, but omits the animation's own set. 9 × 15 = 135 in, 66 out gives its "about 70".
- The animation's Selector runs over the **position in the animation Order**; Select's Range runs over the **text index** (`u = idx / last`). They agree only for Left to Right.
- A layer's `Seed` also seeds the Random Hue colour (`.ET Layer Color`), so it cannot go.

## 1. Inputs that go and come
### Go (full swap as the concept words it)
| Input (type, default) | Goes to / dropped, why |
|---|---|
| **Layer N**, ×8: Rule (menu, Every Letter) | Basis + Rule (same name, new options) |
| Step (int, 2); Offset (int, 0) | N; Shift (sign flips) |
| Start (int, 0); End (int, 0) | Range Start / Range End (needs the count, §2) |
| Probability (float, 0.5) | Share |
| Seed (int, 0) | copied to Select Seed; **stays** for Random Hue |
| **Animation**: Selector (bool, off) | Rule = Range (on) / Every Element (off) |
| Range Start (float, 0); Range End (float, 1); Shape (menu, Square) | same names in Select |
| Range Offset (float, 0) | added into Start and End if static; **no home** if animated |
| Amount (float, 1) | **no home** (Select has no strength) |
| Falloff (menu, None); Radius (float, 1); Feather (float, 0.5) | same names in Select |
| Combine (menu, Multiply) | Select always multiplies; **Add / Subtract have no home** |

Not in the count: the animation's Origin (object), Seed (int, 0) and Basis (Letters) also serve order and timing; they stay. Only Selector, Range Offset, Amount and Combine are names Select lacks.

### Come (`.ET Select`)
| Input (type, default) | Per layer slot (recommended) |
|---|---|
| Basis (menu Letters/Words/Lines, Letters); Rule (menu Every Element/Every Nth/Range/Random, Every Element) | yes |
| N (int, 2); Shift (int, 0, -1000..1000) | yes |
| Range Start (float, 0); Range End (float, 1) | yes |
| Shape (menu, Square) | no: a layer paints yes/no (`Selected`), weights have no use |
| Share (float, 0.5); Select Seed (int, 0) | yes |
| Falloff (None); Origin; Radius (1); Feather (0.5) | no: new feature, not a replacement; add on request |
| Face Side (menu, All) | no: the slot's Front/Back/Side/Bevel/Plate checkboxes already answer it |
| Invert (bool, off) | no: nothing to carry; add on request |
| **New: Start (int, 0), End (int, 0)** as a fifth Rule "Counted Range" | yes: exact, no count needed, names unchanged |

Recommendation: **10 per slot** (80), not 15 (120); unexposed Select inputs stay at their defaults inside `.ET Layers`. Net: `Step`, `Offset`, `Probability` go (24), seven names per slot are new (56).
Animation: **do not swap the Selector**. Keep its 10 inputs and `.ET Range Shape` / `.ET Falloff`, which already are the shared maths. If the owner wants Every Nth or Random there too, add Rule, N, Shift, Share, Select Seed (Basis is shared) and give Select an internal "position" socket fed with `position_in_order`.

## 2. Mapping old → new (per layer slot)
| Old Rule and values | New | Conversion / exactness |
|---|---|---|
| Every Letter | Every Element, Basis Letters | exact |
| Every Nth Letter / Word / Line (Step, Offset) | Every Nth, Basis Letters / Words / Lines | N = Step; Shift = -Offset (old `(i + Offset) mod N`, Select `(i - Shift) mod N`); exact |
| Letter Range / Word Range (Start, End) | Counted Range, Basis Letters / Words | values unchanged; exact, also after the text is edited |
| Random (Probability, Seed) | Random, Basis Letters | Share = Probability, Select Seed = Seed. **Other letters are picked**: old ID is `et_char_index`, Select's is the letter index. Fix: an internal ID socket fed with `et_char_index` by layers |

- Alternative without "Counted Range": Range Start = (Start − 0.5) / last, Range End = (End + 0.5) / last. The updater does not know `last`: it would have to evaluate each old object before the swap and read the max of `et_letter_index` / `et_word_index`. The result is frozen to today's text, and keyframed or driven Start/End cannot be converted. Not recommended.
- Plate: Select returns 0 on the plate; `.ET Layers` keeps its own `OR is_plate` after Select.
- Animation, only if the full swap is chosen: Selector → Rule; Range Offset static → added to both ends; Amount ≠ 1, Combine Add/Subtract and animated Range Offset → no exact result, stop or report; Seed also copied to Select Seed (same Noise); Order other than Left to Right → needs the position socket. (Combine Subtract with Selector off equals Invert.)

## 3. What `update_groups` carries today, and what it needs (`extension/easy_text/update.py`)
- Unchanged by name: `Layer N Seed`, Mode, colours, targets, `Layer N Start` / `End` (if the new inputs keep these names), all animation inputs under the recommendation.
- `Layer N Rule`: same name, so `RENAMED_OPTIONS` fits: each old option → new option + companion `Layer N Basis` (the table needs one entry per slot; existing keys are plain input names).
- Reported as `lost` today: `Layer N Step`, `Offset`, `Probability`, for every slot of every text, even at defaults (`_apply_modifier` lists every vanished name).
- Needed: `MOVED_INPUTS {old name: [(new name, converter)]}`. The converter gets all old values; a list allows fan-out (Seed → Seed and Select Seed). Apply it in `_apply_modifier` and `_apply_panel`, and leave moved names out of `lost`.
- `_Carry`: translate moved names in `missing()` (else an animated Step stops the update) and rewrite paths in `paths`, `panel_paths` and `panel_drivers`. Offset needs the F-curve values and handles negated too, with entries in the undo list.
- Not convertible exactly, so stop with a message naming the input: a driver that reads or writes Offset (sign), a driver with an expression on a converted value, and (alternative only) keyframes on Start/End.
- User presets (JSON by input name, `extension/easy_text/user_presets.py` `apply`) need the same table, or old values are only counted as "skipped".

## 4. What else changes
- Builders: `et_select.py` (`declare_inputs` needs a field subset and `hide_in_modifier`; "Counted Range", ID socket), `et_layers.py` (SLOT_FIELDS, MENU_DEFAULTS), its callers `et_mesh_generation.py`, `et_text_mesh.py`, `et_easy_text.py`; `.ET Letter Rule` goes once unused; `effects.py` must hide Start/End and `SELECT_INPUTS` grows.
- `extension/easy_text/layers.py`: DEFAULTS, MODES ("Random Hue" keeps Seed), RULES parameters and help, the presets TWO_TONE, ALTERNATE, RANDOM (picks change without the ID socket), RAINBOW (`Offset (6-i)%6` → `Shift i`), `draw` (a Basis row); CONFETTI keeps Seed.
- `extension/easy_text/ops.py`: presets set "Selector": False and "Falloff": "None" (REVEAL, TYPEWRITER, DROP, POP, IN_AND_OUT, `_MOTION_BASE`); unchanged under the recommendation.
- Sidebar: layers are drawn by `layers.py` `draw`; the animation is drawn generically from the group interface (`ui.py` `_draw_items`); `effects.py` `_SELECTION`, `_SELECTION_LABELS`, `_selection_hidden` for new Select inputs.
- `docs/06-test-guide.md`: step 5 (Selector, Range End, Shape, Range Offset, Falloff), 6a (Every Nth Letter, Letter Range), 6d (Every Nth, N 2).
- `src/easytext_build/smoke.py`, all inside `main()` (helpers `set_animation`, `letter_weights`): Selector/Range/Shape, Falloff and Combine blocks (unchanged under the recommendation); layer blocks set "Layer 1 Rule" / "Step" (must change).
- Also `verify.py` `main` ("Layer 1 Rule": "Every Nth Letter"), `addon_check.py` (`MOTION_INPUTS`, `check_effects`, `check_layers`, `check_user_presets`), `proto_check.py` (Select cases), `update_check.py` (new cases: every old rule, keyframed Step and Offset).

## 5. Risks and order of work
- The swap stays local: each slot calls one library group (`.ET Letter Rule`), and Select and Animation already share `.ET Range Shape`, so their range maths is identical by construction.
- Order: (1) Select gains subset, Counted Range and ID socket; (2) updater table, `_Carry` and checks against an old file; (3) swap `.ET Layers`; (4) add-on, presets, docs; (5) animation only on the owner's word.
- Panel growth: +4 inputs per slot (+32, +37 with the optional animation five); full 15-input sets would add about 70. Eight Attribute Statistics (one per Select) also need a speed measurement.
- Owner's rule: no input is renamed or moved unless the update carries it; anything inexact stops or is reported by name.

No build before §4 item 19 is decided.
