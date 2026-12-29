# Bucket 5: beginner-friendly UI patterns for styled and 3D text (web research, 2026-12-29)
"n/v" = not verified from a fetched page.

Evidence levels: **[F]** = read from the fetched page. **[S]** = only seen in a web-search result summary of that page
(weaker, re-check before relying on it). Click counts are estimates counted from the documented steps, not measured
(all n/v). "Should copy" means interaction patterns only, no assets or code.

1. Canva (text effects and Animate panel) - https://www.canva.com/help/animate-designs/
   - Beginner path: [S] add text, select it, open **Effects** (side panel) or **Animate**, click a tile. About 3 clicks
     from a text box to a styled or animated text (estimate). Effects are grouped Style / Color / Shape, with sliders
     for intensity, color, direction, transparency, and "Remove effect" at the bottom of the panel
     (https://www.canva.com/help/text-effects/, fetch refused with 403).
   - Previews: [S] hovering an animation in the Animate panel plays it before it is applied; play button for the whole
     page. Before/after and curve editor: none found (n/v).
   - Easy vs. deep: [S] one level only. Extra looks such as 3D extrusion come from separate apps in the Text tab.
   - Layout and feel: [S] contextual toolbar plus side panel of tiles; panel tabs Page / Element / Text (Text tab only
     when text is selected). Tile sizes, undo behaviour: n/v.
   - Rating: [S] ease of use 4.7 on Capterra (whole product); complaints about limited depth of animation and Pro
     gating (https://www.capterra.com/p/168956/Canva/reviews/).
   - For Easy Text: hover plays the preset, click applies it; show only the tabs that fit the selection; a visible
     "None / Remove" entry in every section.

2. Apple Motion (Library preview area and HUD text presets) - https://support.apple.com/guide/motion/use-preset-text-styles-motn159c5016/mac
   - Beginner path: [S] select text, open Library > Text Styles > 2D or 3D, click a style (it shows in the preview
     area), press **Apply** (or drag the style onto the text). About 4 clicks. A HUD route also exists; its steps: n/v
     (the fetched page was cut off before the procedure).
   - Previews: [S] a dedicated preview area in the Library shows the selected style before it is applied.
   - Easy vs. deep: [S] presets in the Library, full parameters in the inspectors, a small floating HUD in between;
     users can save their own style back into the same category.
   - Layout and feel: [S] category list, item list, one large preview, one Apply button; drag and drop as second way.
   - Rating: n/v.
   - For Easy Text: "select = preview, button = apply" for expensive 3D looks; let experts save the current node
     settings as a new tile.

3. Blackmagic DaVinci Resolve (Edit page templates vs. Fusion nodes) - https://www.storyblocks.com/resources/tutorials/how-to-use-customize-templates-in-davinci-resolve
   - Beginner path: [S] Edit page > Effects Library > drag a Fusion title to the timeline > change text and a few
     values in the Inspector. 1 drag plus typing.
   - Previews: n/v (not confirmed from a page read here).
   - Easy vs. deep: [S] the clearest split in this bucket. A template is a node graph underneath, but only selected
     controls appear in the Inspector; opening the Fusion page shows the nodes and is optional.
   - Layout and feel: [S] template list plus inspector on the right.
   - Rating: n/v.
   - For Easy Text: one data model, two views. Easy Mode edits the same modifier inputs as the node panel, never a
     copy, and offers an "Open in expert panel" button. Also: https://cursa.app/en/page/davinci-resolve-fusion-titles-for-beginners-text-lower-thirds-and-timing [S]
     advises beginners to start from a ready title rather than an empty graph.

4. Spline (3D text) - https://spline.design/solutions/3d-typography
   - Beginner path: [F] add text object, type, pick a font, set extrusion and bevel, apply a material (glass, metal,
     gradient, toon) and lighting, animate on a timeline or add hover/click/scroll events, export. Roughly 8 to 12
     actions to an animated result (estimate).
   - Previews: [F] real-time viewport; text stays editable. Preset thumbnails or hover previews: n/v (none described).
     Community templates offer "Remix in Spline".
   - Easy vs. deep: [F] no separate easy mode described; templates are the shortcut.
     [S] animation is built from object states plus events (https://docs.spline.design/interaction-states-events-and-actions/how-state-based-animation-works.md).
   - Layout and feel: n/v from this page.
   - Rating: n/v.
   - For Easy Text: keep the text editable forever; offer "start from a finished scene" tiles (remix), not only
     parameters.

5. Vectary (3D Text) - https://help.vectary.com/documentation/design-process/design-mode/3d-text
   - Beginner path: [S] open editor, pick "3D Text" from the primitives (box) menu, edit font, size, depth, quality in
     the properties panel. About 3 clicks to 3D text; animation: n/v.
     (Tutorial: https://www.vectary.com/3d-modeling-blog/3d-typography-how-to-create-3d-text-in-vectary/index.html)
   - Previews: [S] live editor viewport. Others n/v.
   - Easy vs. deep: [S] per-letter editing requires converting to geometry, a one-way step.
   - Layout and feel: n/v.
   - Rating: [S] 4.7/5 from 8 G2 reviews, "very easy learning curve"; reports of lag, and one report of duplicated text
     reverting to the default text (https://toolradar.com/tools/vectary, https://ca.trustpilot.com/review/vectary.com).
   - For Easy Text: never require a destructive conversion in Easy Mode; test that duplicate keeps the typed text.

6. Womp - https://www.womp.com/blogs/getting-started-with-3d-modeling-why-womp-is-the-best-tool-for-beginners
   - Beginner path: [S] browser, no install, hands-on primitives that melt together. Text tool steps: n/v.
   - Previews: n/v.
   - Easy vs. deep: n/v.
   - Layout and feel: n/v.
   - Rating: [S] about 4.7 from 7 reviews (tiny sample); reviewers call it friendly, but one found the UI
     "a little overwhelming" at first; some lag (https://www.producthunt.com/products/womp-3/reviews).
   - For Easy Text: even "toy-like" tools overwhelm when everything is visible at once; reveal one step at a time.
     Weak entry, do not count it among the strong hits.

7. Adobe Express (Firefly text effects) - https://helpx.adobe.com/uk/express/using/text-effects.html
   - Beginner path: [S] choose Generate text effects, type a short description (or start from a preset), pick
     font / tint / style, press **Generate**. About 4 actions to a styled text; animation is not part of this path.
   - Previews: [S] the 3D generator page shows four result variants per run
     (https://www.adobe.com/express/feature/ai/design/text-effects/3d). Plan limits are stated inconsistently (n/v).
   - Easy vs. deep: [S] wizard-like prompt panel only; no deep controls found.
   - Layout and feel: [S] side panel with presets near the text options.
   - Rating: n/v.
   - For Easy Text: a "Surprise me / Variations" button that returns four combinations of existing presets (no AI
     needed), pick one, then fine tune.

8. Adobe Substance 3D Stager (3D text) - https://helpx.adobe.com/substance-3d-stager/desktop/objects/3d-text.html
   - Beginner path: [S] Assets > Starter assets > 3D text, click to add, edit text, extrusion and bevel in the
     Properties panel (object tab), appearance in the material tab. About 3 clicks to 3D text. Fetch refused (403).
   - Previews: [S] live viewport; bevel is chosen from named edge styles (Classic, Round, Convex, Step, outline
     variants, No bevel). Whether they have thumbnails: n/v.
   - Easy vs. deep: [S] starter assets are the easy layer, properties the deep one.
   - Layout and feel: [S] asset panel plus properties panel.
   - Rating: n/v. Adobe Dimension (predecessor): status and text features n/v.
   - For Easy Text: offer profiles as named shape tiles (draw the cross section), not as numbers.

9. BlenderKit asset bar - https://github.com/BlenderKit/blenderkit/wiki/BlenderKit-add-on-documentation
   - Beginner path: [F] type a search in the 3D view header, results fill a floating asset bar, click or drag an asset
     into the scene. 2 actions after install and search.
   - Previews: [F] thumbnails (uploads use square images of at least 512x512); drag shows an outline box at the drop
     point. Hover preview: n/v (not in the page).
   - Easy vs. deep: [F] bar for browsing; filters, tabs and many per-asset hotkeys for power users.
   - Layout and feel: [F] floating, movable bar over the viewport; scroll wheel and side arrows for paging; eye icon
     or ";" to hide; ESC cancels a drag before anything is downloaded; search history; bookmarks; rating in place.
   - Rating: n/v (no review page fetched).
   - For Easy Text: ESC always cancels without side effects; the overlay is movable and can be hidden with one key.

10. Poliigon Blender add-on - https://help.poliigon.com/en/articles/6342599-poliigon-blender-addon
    - Beginner path: [F] select object, press **Apply** on a tile (materials) or set the 3D cursor and press
      **Import** (models); adjust afterwards in the F9 redo panel.
    - Previews: [F] grid with adjustable thumbnail size; larger thumbnail and detail viewer; "Quick Preview" (eye icon)
      puts a low-resolution watermarked version of a material on the selected object.
    - Easy vs. deep: [F] one-button apply in the grid; resolution, LOD and link options sit behind menus and F9.
    - Layout and feel: [F] sidebar panel; state icons on tile corners (local, new, free); filter views All / Owned /
      Local / Imported; assets per page setting.
    - Rating: n/v.
    - For Easy Text: "try on my text" separate from "keep it"; small corner badges (heavy to render, animated, needs
      font); adjustable tile size.

11. polygoniq engon (botaniq, traffiq) - https://docs.polygoniq.com/engon/1.5.1/panels/engon/spawning_assets/
    - Beginner path: [F] open the browser (button or E), press the asset's name button; it applies to the selection or
      spawns a new object if nothing suitable is selected.
    - Previews: [F] square thumbnail grid with a preview-scale setting. Clicking the image does not spawn (only the
      name button does), a documented trap.
    - Easy vs. deep: [F] spawn button for beginners; dropdown per asset and "spawn options" for experts.
    - Layout and feel: [F] browser drawn over the Preferences area (fragile: needs a "Fix layout" button); relevance
      sorting when searching.
    - Rating: n/v.
    - For Easy Text: the whole tile is the hit area; always do something sensible with nothing selected (create the
      text); do not hijack a Blender editor whose state can break the UI.

12. Cinema 4D Asset Browser and Capsules - https://help.maxon.net/c4d/2027/en-us/Content/html/79839.html
    - Beginner path: [F] open the Asset Browser, pick a category, double-click or drag an asset (presets and scenes
      included) into the scene.
    - Previews: [F] asset list with optional Details panel. Animated previews: n/v.
    - Easy vs. deep: [S] Capsules are node setups packaged as ready parametric objects
      (https://www.maxon.net/capsules).
    - Layout and feel: [F] category tree left, assets right, details optional, back/forward history.
    - Rating: n/v.
    - For Easy Text: a node group wrapped as a "capsule" with few exposed inputs; history buttons in the browser.

13. Jitter (text animation templates) - https://jitter.video/templates/text/
    - Beginner path: [S] click a template, it opens in the editor, change the text, export. About 3 actions to
      animated text, the shortest animated path found.
    - Previews: [S] template gallery; hover playback n/v.
    - Easy vs. deep: [S] templates and animation presets first; per-preset easing intensity sliders
      (https://jitter.video/changelog/2023-11-08-easings-intensity/), custom easing curves added later
      (https://jitter.video/changelog/2025-02-18-custom-easings).
    - Layout and feel: n/v.
    - Rating: [S] one review calls it motion design for true beginners
      (https://www.makeuseof.com/what-is-jitter-motion-design-tool/).
    - For Easy Text: three layers of easing: preset name, one intensity slider, custom curve.

14. easings.net - https://easings.net/
    - Beginner path: [F] pick a tile from a grid of named functions, open its detail section, copy.
    - Previews: [F] curve-labelled tiles (graph glyph n/v from text), demos on size, position and transparency, and
      "this function vs. linear" side by side.
    - Easy vs. deep: [F] gallery first, math and code further down.
    - Layout and feel: [F] uniform grid, one click to detail.
    - Rating: n/v.
    - For Easy Text: show each easing as curve plus moving letter, always next to linear.

15. cubic-bezier.com - https://cubic-bezier.com/
    - Beginner path: [F] drag two handles, watch the preview, compare with library curves. 1 drag.
    - Previews: [F] curve editor, motion preview, side-by-side compare, duration control.
    - Easy vs. deep: [F] saved library curves for beginners, handles for experts.
    - Layout and feel: [F] single screen; permalinks and curve import/export.
    - Rating: n/v.
    - For Easy Text: an "advanced" drawer with two large handles, a duration value and a compare ghost.

16. Unity presets in the Inspector - https://docs.unity.com/en-us/engine/6000.7/manual/assets-and-media/presets/apply
    - Beginner path: [F] select object, click the slider icon at the top of the Inspector, search and pick in the
      Select Preset window (or drag a preset onto the component). About 3 clicks.
    - Previews: none documented (n/v).
    - Easy vs. deep: [F] presets copy values, no live link; individual properties can be excluded from a preset.
    - Layout and feel: [F] small popup with search.
    - Rating: n/v. Unreal Engine preset browsing: n/v.
    - For Easy Text: applying a preset copies values and keeps the typed text and font; "keep my color / my motion"
      locks are the beginner form of property exclusion.

17. BoxCutter / HardOps (HUD and pie) - https://boxcutter-manual.readthedocs.io/en/latest/menus/
    - Beginner path: [S] Alt+W starts the tool, D opens the pie; active hotkeys are listed in the N panel while
      cutting. Keyboard driven, not a beginner model.
    - Previews: [S] live in-viewport drawing.
    - Easy vs. deep: n/v.
    - Layout and feel: [S] floating HUD and pie; hotkey conflicts and a missing help button have been reported
      (https://hardops-manual.readthedocs.io/en/latest/faq/). HUD fading, Machin3tools HUD: n/v.
    - Rating: n/v.
    - For Easy Text: print the two or three valid keys (Esc, Enter, Space) on the overlay; never depend on hotkeys.

18. Figma plugin "3D Text Viz" (third-party mirror listing) - https://figma-web.pages.dev/plugins/1587119869246980226
    - Beginner path: [S] run plugin, type, pick a material preset (Matte, Glossy, Chrome, Neon), set extrusion and
      rotation sliders, export PNG or vector. About 4 actions.
    - Previews: [S] n/v beyond the existence of sliders and presets.
    - Easy vs. deep: [S] single small panel.
    - Layout and feel: n/v.
    - Rating: [S] very small (156 installs, 2 likes); unconfirmed against the official Figma page.
    - For Easy Text: four material tiles and two sliders are enough for a first result. Weak entry.

## Patterns across the bucket

- **Gallery first, parameters second.** Canva, Motion, the asset browsers and Jitter start from finished looks.
  Beginners choose, then adjust two to four values. Start the overlay with a finished, good-looking default.
- **Try before keep.** Hover or select previews (Canva hover, Motion preview area, Poliigon Quick Preview), a separate
  commit, and a free way back (Esc restores the state before the overlay opened; one undo step per apply).
- **Preview types by value for Easy Text:** (1) live viewport on the user's own text, (2) pre-rendered thumbnail tiles,
  (3) looping animation preview on the hovered tile only, (4) small curve diagrams for easing and bevel profiles,
  (5) a final rendered still on demand. Before/after toggles and timing diagrams were not confirmed in any studied
  tool; a simple in / hold / out bar is a proposal of this report.
- **Easy and deep share one data set** (Resolve templates, Cinema 4D Capsules): Easy Mode writes the same modifier
  inputs the expert panel shows, so switching never loses work.
- **Traps to avoid:** tiles whose picture is not clickable (engon), one-way conversions (Vectary per letter), key-only
  operation (BoxCutter), borrowing a Blender editor for the UI (engon), everything visible at once (Womp review).
- **Animation in three depths:** named preset, one strength or speed slider, custom curve (Jitter, cubic-bezier.com).
- **Always a "None" and a "Reset"** in each section, plus search only once there are more tiles than one screen.

### Recommended Easy Mode overlay (design proposal, not verified in Blender)

Entry: one large button "Easy Mode" at the top of the add-on panel. With no Easy Text object, it creates one with a
good default, frames it in the view and opens the overlay.

Layout (sizes at UI scale 1.0, multiply by the Blender UI scale):
- A dock on the right, about 360 px wide, so the live 3D viewport stays the large preview. A full-screen modal would
  hide the best preview.
- Header: text field (first focus), Undo, Close. Footer: **Done** (primary, 44 px high), Cancel (restores), "Expert
  settings".
- Five sections as a stepper that can be visited in any order:
  1. **Style** (complete looks): tiles 156 x 110 px, two per row. Counts as "first result" after one click.
  2. **Shape**: depth slider, bevel profile tiles 72 x 72 px drawn as cross-section diagrams.
  3. **Material**: color swatches at least 40 px, material tiles with rendered sphere or letter thumbnails.
  4. **Motion**: tiles (None, In, Loop, Out), hovered tile plays; speed slider; in / hold / out timing bar; easing
     tiles with curve, custom curve behind "More".
  5. **Render**: camera and light presets as tiles, "Preview render" button, "Export".
- At most 4 sliders visible per section; every control has a default and double-click or a small arrow resets it.

Live vs. pre-rendered:
- **Live:** the user's text, depth, bevel, color, font, animation playback in the viewport.
- **Pre-rendered at build time:** style, material and light thumbnails (PNG, rendered once at 2x tile size), and short
  frame strips (for example 12 to 24 frames) for motion tiles. Ship them with the extension.
- **Drawn procedurally:** easing curves, bevel profiles, timing bar.
- **On demand:** final still render, with progress and Esc to cancel.

Still to check against Blender 5.2 before building (not researched here): modal operator with gpu/blf drawing, event
handling over the viewport, image loading for tiles, UI scale, undo grouping.
