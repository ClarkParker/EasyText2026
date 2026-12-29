# Bucket 6: text animation vocabulary, easing, falloffs and open references (web research, 2026-12-29)
"n/v" = not verified from a fetched page.

Method notes: pages were read through a summarising fetch tool, so re-check exact wording and formulas at the URL before hard-coding them. Entries marked "(search result)" rest on search snippets only. We borrow ideas and formulas, not code.

## Hits

1. lottie-web text range selector math - https://raw.githubusercontent.com/airbnb/lottie-web/master/player/js/utils/text/TextSelectorProperty.js
   - Defines: the clearest open formula set for an After Effects style range selector. With units = percent, `divisor = 100/totalChars`; `s = Start/divisor + Offset/divisor`, `e = End/divisor + Offset/divisor`, swapped if s > e. With `L = e - s` and `u = clamp((i - s + 0.5)/L, 0, 1)`: Ramp Up `m = u`; Ramp Down `m = 1 - u`; Triangle `m = 1 - |2u - 1|`; Round, with `t = clamp(i + 0.5 - s, 0, L)` and `x = t - L/2`, `m = sqrt(1 - (x/(L/2))^2)`; Smooth `m = (1 - cos(2*pi*t/L))/2`; Square `m = clamp(e - i, 0, 1)` for `i >= floor(s)` (partial coverage of the first and last letter). Ease: cubic Bezier applied to m; MinEase (ne) > 0 gives x1 = ne/100, y1 = 0, else x1 = 0, y1 = -ne/100; MaxEase (xe) > 0 gives x2 = 1 - xe/100, y2 = 1, else x2 = 1, y2 = 1 + xe/100. Smoothness k < 1: `m = clamp((m - (0.5 - k/2))/k, 0, 1)`. Result `m * Amount/100`. Randomize is not in this file (n/v how it is done).
   - Licence: lottie-web is MIT (n/v, licence file not fetched).
   - Maps to nodes: i = letter index (or word/line index), total = domain size; every shape is a few Math nodes, the menu a Menu Switch. The output is the per-letter weight that multiplies Move/Rotate/Scale.
   - Risk: AE's own shapes may differ slightly; L = 0 needs a guard (the source special-cases it).

2. Lottie text animator documentation - https://lottiefiles.github.io/lottie-docs/text/
   - Defines: a text range = selector + style. Selector fields: Start, End, Offset, Range Units (percent or index), Based On (characters, characters excluding spaces, words, lines), Shape (Square, Ramp Up, Ramp Down, Triangle, Round, Smooth), Min Ease, Max Ease, Max Amount, Smoothness, Randomize, Expressible. Style: position, rotation, scale, opacity, fill, stroke.
   - Licence: documentation licence n/v.
   - Maps to nodes: a ready-made parameter list for our selector group; "Based On" picks the index field (letter, letter without spaces, word, line).
   - Risk: no formulas on the page (use entry 1).

3. After Effects range and expression selectors (search result) - https://dev.to/kocreative/after-effects-text-animation-and-the-expression-selector-a2l and https://community.adobe.com/t5/after-effects-discussions/ae-s-text-tool-range-selector-visualizer-video-logic-table/m-p/15334792
   - Defines: the expression selector is evaluated per character with `textIndex`, `textTotal`, `selectorValue`; the default expression is `selectorValue * textIndex/textTotal`. Ease High/Low soften the fully/partially selected transitions; Smoothness applies only to Square. Randomize Order belongs to the range selector and is not readable from an expression selector. The official page https://helpx.adobe.com/after-effects/using/animating-text.html returned 403; Wiggly selector parameters are n/v.
   - Licence: proprietary product; borrow the concept only.
   - Maps to nodes: the "expression selector" is simply a field input: let a user plug any float field that multiplies the selector weight.
   - Risk: community sources, not the manual.

4. anime.js stagger (MIT) - https://raw.githubusercontent.com/juliangarnier/anime/master/src/utils/stagger.js (docs: https://animejs.com/documentation/utilities/stagger , licence: https://raw.githubusercontent.com/juliangarnier/anime/master/LICENSE.md)
   - Defines: `from` = first (default) / center / last / random / index / [x,y(,z)]; `grid`, `axis`, `ease`, `reversed`, `start`, `total`, `use` (custom index), `jitter`, `seed`, `modifier`. Math: distance `d_i = |from - i|` (center: from = (n-1)/2), grid distance is Euclidean; `v_i = ease(d_i/dmax) * dmax`; reversed `v_i = dmax - v_i`; delay = start + spacing * v_i, where spacing = fixed step, or (b - a)/dmax for a range [a,b]. Jitter is added afterwards as `rng(-1,1) * magnitude`.
   - Licence: MIT, Copyright (c) 2025 Julian Garnier.
   - Maps to nodes: the whole order system in one field: distance from an origin index or position, normalise with an Attribute Statistic max, run through a float curve, multiply by the step. Random uses Random Value with a seed, or Sort Elements for a true permutation.
   - Risk: a distance-based "center" gives pairs of letters the same delay (intended, but differs from a strict rank order).

5. GSAP staggers (search result) - https://www.gsap.com/resources/getting-started/Staggers/
   - Defines: `each` (fixed gap) versus `amount` (total time split over all elements); `from` = start / center / edges / end / random / index / [0.5,0.5] on grids; `grid`, `axis`, `ease`. Page itself served a bot check, so this is from search snippets.
   - Licence: GSAP "Standard No Charge" licence (effective 2025-04-30, search result https://open.windriver.com/info/uni-license-list/licenses/gsap-standard-no-charge-2025.html): free, but restricts use in visual no-code animation builders that compete with Webflow. Do not copy any GSAP code.
   - Maps to nodes: offer both "Delay per Letter" and "Total Stagger" (step = amount/dmax), so long texts keep a fixed overall length.
   - Risk: licence restriction could matter for a visual animation tool; ideas and parameter names only.

6. Penner easing set, easings.net - https://easings.net/ and https://raw.githubusercontent.com/ai/easings.net/master/src/easings/easingsFunctions.ts
   - Defines: 30 curves (In, Out, InOut of Sine, Quad, Cubic, Quart, Quint, Expo, Circ, Back, Elastic, Bounce). Verified constants: Back c1 = 1.70158, c2 = c1*1.525, c3 = c1+1; Elastic c4 = 2*pi/3, c5 = 2*pi/4.5; Bounce n1 = 7.5625, d1 = 2.75. Formulas (standard definitions, exact expressions n/v against the file): inQuad..Quint `x^n`, out `1-(1-x)^n`; inSine `1-cos(x*pi/2)`; inExpo `2^(10x-10)` (0 at 0); inCirc `1-sqrt(1-x^2)`; inBack `c3*x^3 - c1*x^2`; outBack `1 + c3*(x-1)^3 + c1*(x-1)^2`; outElastic `2^(-10x)*sin((10x-0.75)*c4) + 1` (0 and 1 pinned); outBounce four parabolas: x<1/d1: n1*x^2; x<2/d1: n1*(x-1.5/d1)^2+0.75; x<2.5/d1: n1*(x-2.25/d1)^2+0.9375; else n1*(x-2.625/d1)^2+0.984375. InOut = mirrored halves.
   - Licence: the easings.net repository LICENSE is GPL v3 (https://raw.githubusercontent.com/ai/easings.net/master/LICENSE). Implement from the mathematics, never port the file. Licence of Penner's original equations n/v.
   - Maps to nodes: each curve is a small Math chain on the clamped per-letter progress; group them behind a Menu Switch.
   - Risk: 30 curves make a long menu; Back and Elastic leave [0,1], so downstream Map Range must not clamp.

7. W3C CSS Easing Functions Level 2 - https://www.w3.org/TR/css-easing-2/
   - Defines: cubic-bezier with P0=(0,0), P3=(1,1): ease (0.25,0.1,0.25,1), ease-in (0.42,0,1,1), ease-out (0,0,0.58,1), ease-in-out (0.42,0,0.58,1); `steps(n, jump-start|jump-end|jump-none|jump-both)`; `linear(...)` piecewise-linear point list.
   - Licence: W3C document licence (n/v); control points are facts.
   - Maps to nodes: a Float Curve node can draw these but is not a numeric x1,y1,x2,y2 input; steps() = `floor(p*n)/n` gives typewriter and stop-motion looks.
   - Risk: a true cubic-bezier needs solving x(t)=p (Newton iterations or a sampled curve); costly in nodes.

8. Material 3 motion tokens - https://raw.githubusercontent.com/material-components/material-components-android/master/docs/theming/Motion.md
   - Defines: standard (0.2,0,0,1); standard decelerate (0,0,0,1); standard accelerate (0.3,0,1,1); emphasized = path `M 0,0 C 0.05,0, 0.133333,0.06, 0.166666,0.4 C 0.208333,0.82, 0.25,1, 1,1`; emphasized decelerate (0.05,0.7,0.1,1); emphasized accelerate (0.3,0,0.8,0.15); durations short 50-200 ms, medium 250-400, long 450-600, extra long 700-1000 in 50/100 ms steps. Springs (damping ratio, stiffness): fast spatial 0.9/1400, default spatial 0.9/700, slow spatial 0.9/300, effects 1/3800, 1/1600, 1/800.
   - Licence: repository licence Apache-2.0 (n/v).
   - Maps to nodes: entrance = emphasized decelerate, exit = emphasized accelerate; "Speed: Short/Medium/Long" presets set duration.
   - Risk: UI timings are fast for video titles; offer a x2 to x3 scale.

9. Apple "Animate with springs" (WWDC23) - https://developer.apple.com/videos/play/wwdc2023/10158/
   - Defines: a spring from two numbers, duration and bounce: mass = 1, stiffness = (2*pi/duration)^2, damping = 4*pi*(1-bounce)/duration for bounce >= 0 (the fetched summary garbled the damping expression; this form is from prior knowledge, n/v). Bounce advice: 0 default, 0.15 brisk, 0.3 noticeably bouncy, above about 0.4 too much for UI. Presets smooth/snappy/bouncy (search result, https://developer.apple.com/documentation/swiftui/animation/smooth.md).
   - Licence: Apple documentation, all rights reserved; physics formulas only.
   - Maps to nodes: damping ratio z = 1 - bounce, w = 2*pi/duration. Closed form for z<1: `p(t) = 1 - e^(-z*w*t) * (cos(wd*t) + (z*w/wd)*sin(wd*t))`, wd = w*sqrt(1-z^2); for z=1: `1 - e^(-w*t)*(1 + w*t)` (textbook oscillator, not from the page). No simulation zone needed.
   - Risk: a spring never ends exactly; snap to 1 after a settle time.

10. react-spring presets (MIT n/v) - https://raw.githubusercontent.com/pmndrs/react-spring/main/packages/core/src/constants.ts
    - Defines: (tension, friction), mass 1: default 170/26, gentle 120/14, wobbly 180/12, stiff 210/20, slow 280/60, molasses 280/120.
    - Licence: MIT (n/v).
    - Maps to nodes: w = sqrt(tension/mass), z = friction/(2*sqrt(tension*mass)), then the closed form of entry 9. Gives named "feel" presets.
    - Risk: slow and molasses are overdamped (z>1) and need the third closed form, or clamp z to 1.

11. Motion (motion.dev) transitions - https://motion.dev/docs/react-transitions
    - Defines: spring defaults as listed on the page: stiffness 1, damping 10, mass 1, duration-based bounce 0.25, restDelta 0.01, restSpeed 0.1; `visualDuration` overrides duration; tween duration 0.3 s (0.8 s with keyframes); `delayChildren` with `stagger()`.
    - Licence: library MIT (n/v).
    - Maps to nodes: confirms "bounce + visual duration" as the user-facing pair; restDelta gives the settle test.
    - Risk: the stiffness default of 1 looks odd; do not adopt it without checking the source.

12. Cinema 4D Fields - https://help.maxon.net/c4d/en-us/Content/html/58091.html
    - Defines: field shapes Spherical (1 at origin, linear to 0 at the edge), Linear, Box, Radial; Step (by clone numbering); Random; time-based; Shader and Sound; a layered field list with blend modes (Normal, Add, Subtract, Multiply), per-field remapping and colour remap, value trim 0-100 %. Exact remap parameters (inner offset, contour) and Delay effector parameters n/v (those pages returned 404).
    - Licence: proprietary; concept only.
    - Maps to nodes: falloff = f(letter position in an Empty's space); remap = Map Range + Float Curve; layering = Math/Mix. Delay = evaluate the animation at time - lag per letter (no state).
    - Risk: a stack of N layers is awkward in node groups; offer two falloff slots with a blend mode.

13. MOPs falloffs (Houdini, search result) - https://github.com/toadstorm/MOPS/wiki/Basics
    - Defines: Generators, Modifiers, Falloffs; falloff nodes write a per-point weight `mops_falloff` (0 = no effect) that modifiers multiply by. Noise and Combine falloff details n/v.
    - Licence: LGPL-3.0 per a mirror (n/v); paid MOPs+ parts exist. Concept only.
    - Maps to nodes: exactly our architecture: one named weight field "et_weight" computed once, consumed by every transform stage.
    - Risk: thinly verified.

14. Manim text creation animations - https://raw.githubusercontent.com/ManimCommunity/manim/main/manim/animation/creation.py (class list: https://docs.manim.community/en/stable/reference/manim.animation.creation.html)
    - Defines: AddTextLetterByLetter (0.1 s per char), AddTextWordByWord, RemoveTextLetterByLetter, TypeWithCursor, UntypeWithCursor, Write/Unwrite (outline drawing then fill). Write defaults: run_time 1 s below 15 glyphs else 2 s; `lag_ratio = min(4/max(1, n), 0.2)` (delay as a fraction of one letter's duration); linear rate function, `reverse` False.
    - Licence: MIT (n/v).
    - Maps to nodes: lag_ratio is a length-independent stagger model: per-letter t = clamp((T*(1+(n-1)*r) - i*r)/1, 0, 1). Write = Trim Curve on the glyph curves, then fill.
    - Risk: trim on filled text needs separate stroke and fill geometry.

15. Typed.js typewriter - https://raw.githubusercontent.com/mattboldt/typed.js/main/README.md
    - Defines: typeSpeed, startDelay, backSpeed, backDelay (700 ms), smartBackspace (keep the common prefix between strings), shuffle, loop, loopCount, fadeOut (500 ms), showCursor, cursorChar "|", `^1000` pause syntax. Speeds default to 0.
    - Licence: GPL-3.0 or commercial. Ideas only, no code.
    - Maps to nodes: visible = i < floor(t*cps); cursor = a bar placed at the end of the last visible letter, blinking by `fract(t/period) < 0.5`; pauses = extra delay added at a marker index.
    - Risk: several strings and smart backspace need string nodes and more design.

16. Splitting.js index variables - https://splitting.js.org/guide.html
    - Defines: split plugins words, chars, lines, items, cols, rows, grid; per-element `--char-index`, `--word-index`, `--row-index`, `--col-index` and `--char-total`, `--word-total`, `--line-total`.
    - Licence: MIT (n/v).
    - Maps to nodes: store letter/word/line index and the three totals as named attributes before realizing; all order modes derive from them.
    - Risk: word and line index must be computed from string positions in GN.

17. GSAP ScrambleTextPlugin (search result) - https://gsap.com/docs/v3/Plugins/ScrambleTextPlugin/
    - Defines: scramble/decode: `text` (target), `chars` (pool: upperCase, lowerCase or custom such as "XO", "0123456789"), `revealDelay` (hold before letters resolve), `speed` (re-roll rate), `newClass`; a right-to-left option is mentioned only by a third party (n/v).
    - Licence: GSAP licence (entry 5). Concept only.
    - Maps to nodes: while t < reveal_i show a random glyph instance with ID = (i, floor(t*rate)); afterwards the real glyph. Reveal order comes from the stagger field.
    - Risk: needs a pre-built glyph pool; proportional fonts jitter (keep the final letter's advance).

18. Kinetic Typography Engine (Lee, Forlizzi, Hudson, UIST 2002; search result) - https://www.cs.cmu.edu/~johnny/kt and https://dblp.uni-trier.de/rec/conf/uist/LeeFH02.html
    - Defines: a research framework that composes expressive text from low-level per-glyph property changes on a time-based animation model; no preset taxonomy was verified.
    - Licence: Java library with a 2002 copyright notice (https://www.cs.cmu.edu/~johnny/kt/dist); terms n/v.
    - Maps to nodes: supports the design "few primitives (property x weight x time curve), many presets".
    - Risk: old; paper text not read.

Not covered or unconfirmed: Rive, Apple HIG motion page, Material web spec pages (no values returned), Disney's 12 principles (no page fetched).

## Patterns across the bucket

- One pipeline covers almost every effect: `value = property offset * weight(i) * (1 - ease(progress(i, t)))`, where progress = `clamp((t - delay_i)/duration, 0, 1)` (entries 1, 4, 13).
- Keep order (who goes when) separate from the selector (how much each letter is affected): order = First, Last, Center, Edges, Random (seed), Index origin, Spatial (Empty); unit = Letter, Letter without spaces, Word, Line.
- Stagger needs three modes: fixed Step (s), Total (s), and Overlap ratio (Manim lag_ratio). Grid/2D order comes free from using positions.
- Selector model to adopt: Lottie's range selector (Start, End, Offset, six shapes, Ease High/Low, Smoothness, Amount, Random order), plus a spatial falloff (Linear, Sphere, Box, Noise) with remap curve, combined by Add/Subtract/Multiply, plus an open "Weight" field input.
- Easing set to ship: Linear; Quad, Cubic, Quart, Expo, Sine (In/Out/InOut); Back, Elastic, Bounce (Penner, constants in entry 6); Material standard (0.2,0,0,1), emphasized decelerate (0.05,0.7,0.1,1), emphasized accelerate (0.3,0,0.8,0.15); Steps(n); Spring(duration, bounce); Custom Float Curve.
- Default timings (our proposal, informed by entries 8, 9, 14): letter duration 0.4-0.6 s; step 0.03-0.05 s per letter, 0.08-0.12 s per word, 0.15-0.25 s per line; keep total stagger under about 1.5 s; exits about 30 % shorter than entrances; spring bounce 0.15 (0.3 playful); store seconds and convert with the scene frame rate.
- The 12 principles as type defaults (general animation knowledge, n/v): slow in/out = easing; follow through and overlapping action = stagger plus Back/spring; anticipation = small opposite pre-move; squash and stretch = volume-preserving scale on bounce; arcs = move plus rotate together.
- Geometry Nodes limits to check before promising: per-letter opacity and blur need a shader attribute or render settings (motion blur, not true blur-in); morph/liquid needs matched topology or a remesh; these are the highest-risk presets.

### Proposed presets (all values are our proposal; "d" = duration per unit in s, "st" = step in s)

| # | Name | Unit / order | Parameters | Ease | d / st |
|---|------|--------------|------------|------|--------|
| 1 | Typewriter | letter, first | cursor on, blink 1.0 s, pause markers | Steps | 0 / 0.08 |
| 2 | Untype | letter, last | cursor on | Steps | 0 / 0.04 |
| 3 | Fade In | letter, first | alpha 0 to 1 (shader attribute) | Sine Out | 0.4 / 0.03 |
| 4 | Rise | letter, first | Z/Y offset -0.6 em, fade | Emphasized decel | 0.5 / 0.04 |
| 5 | Slide In | word, first | X offset -1.5 em, fade | Cubic Out | 0.5 / 0.1 |
| 6 | Line Reveal Up | line, first | Y -1 em, clip plane at baseline | Quart Out | 0.6 / 0.15 |
| 7 | Cascade Drop | letter, first | Y +2 em | Bounce Out | 0.8 / 0.05 |
| 8 | Scale Pop | letter, first | scale 0 to 1 | Back Out | 0.4 / 0.04 |
| 9 | Elastic Pop | letter, center | scale 0 to 1 | Elastic Out | 0.9 / 0.04 |
| 10 | Spring Up | letter, first | Y -1 em, bounce 0.3 | Spring | 0.5 / 0.035 |
| 11 | Flip X | letter, first | rotate X 90 deg to 0, pivot baseline | Back Out | 0.6 / 0.05 |
| 12 | Door Flip Y | letter, edges | rotate Y 90 deg to 0, pivot left edge | Cubic Out | 0.6 / 0.05 |
| 13 | Spin In | letter, random | rotate Z 180 deg, scale 0.3 | Expo Out | 0.7 / 0.03 |
| 14 | Extrude Grow | letter, first | extrude depth 0 to full | Cubic InOut | 0.8 / 0.05 |
| 15 | Wave Loop | letter, first | Y = A sin(2 pi (t f - i k)); A 0.15 em, f 1 Hz, k 0.08 | Sine | loop |
| 16 | Pulse Loop | word, first | scale 1 to 1.1, Smooth selector sweeping Offset | Sine InOut | loop 1.2 |
| 17 | Wiggle | letter, random | noise position/rotation, amp, freq 2 Hz, seed | none | loop |
| 18 | Scramble Decode | letter, first/random | pool, rate 20 Hz, reveal delay 0.3 | Steps | 0.6 / 0.05 |
| 19 | Glitch | letter, random per tick | X jitter 0.1 em, slice, probability 0.2, 12 Hz | Steps | 0.5 burst |
| 20 | Explode | letter, center | radial + noise velocity, spin, optional gravity | Expo In | 0.8 / 0.01 |
| 21 | Assemble | letter, random | reverse of Explode | Expo Out | 1.0 / 0.02 |
| 22 | Counter Roll | digit, last | value from-to, vertical digit strip | Quart Out | 1.5 / 0.08 |
| 23 | Wipe Reveal | spatial Linear falloff | angle, feather, offset | Cubic InOut | 0.8 total |
| 24 | Radial Reveal | spatial Sphere falloff (Empty) | radius, feather | Cubic Out | 1.0 total |
| 25 | Write On | letter, first | trim outline then fill; lag = min(4/n, 0.2) | Linear | total 1-2 |
| 26 | Path Ride | letter, first | curve object, offset, align to tangent | Cubic InOut | 2.0 / by advance |
| 27 | Tracking In | line, center | letter spacing 0.5 em to 0 | Expo Out | 0.9 / 0 |
| 28 | Squash Bounce | letter, first | drop with volume-preserving squash | Bounce Out | 0.8 / 0.06 |
| 29 | Morph / Liquid | letter | resample or remesh between shapes (high risk) | Sine InOut | 1.0 / 0.03 |

Every preset should also work as an exit (reverse progress, accelerate ease) and as a loop (once, repeat, ping-pong).
