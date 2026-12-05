# Canopy design system · v2.0

Written 5 Dec 2026 by the designer (Jacklyn) with Claude. Built to be read by another agent (Lovable or Claude) that will build and expand the Canopy screens. Everything here is decided unless it is under a heading that says **Proposed** or **Open**.

---

## 0. How to use this file

1. Read sections 1 and 2 first. They say what Canopy is and what to protect.
2. Copy `tokens.css` (section 14 and the zip) into the project and use the tokens, not raw hex values. Never invent a colour, a font size or a spacing value that is not in this file.
3. Use the SVG files in `assets/` as they are. Do not redraw the logo or any icon. If a new icon is needed, follow section 7.
4. Build screens from section 12 (key screens), using the components in section 9 and the trace rules in section 10.
5. When something here is silent, choose the calmer option, then add your choice to section 16 so the designer can review it.

**Status labels used in this file**
- **Decided**: approved by the designer.
- **Proposed**: drawn by Claude, not reviewed. Safe to use, flag it in your summary.
- **Open**: not decided. Ask.

**Assumed stack (Open, confirm):** React, TypeScript and Tailwind, with shadcn/ui as the component base. Desktop first at 1440px, responsive down to 360px. Tokens are plain CSS variables so they work with any stack.

---

## 1. What Canopy is

Canopy traces what AI agents do inside a business. It records every input an agent received and every action it took, joins them into a trace, and raises a flag when something is wrong. The record is append-only and hash-chained, so it can be handed to an auditor as proof.

- **Primary user: the owner.** A calm solo business owner who is not technical. They want to glance, trust, and act only when something needs them.
- **Secondary user: the auditor.** Reads the same record, checks the chain, and sees which links were judged by an LLM and which were recorded.
- **Demo business: a café run by agents.** Ordering, Purchasing, Finance and Marketing do the work. Sample data throughout this file comes from the café.
- **Deadline context.** The deck and a 45–60 second demo video are due 5 Dec 2026 at 16:00 CET. The demo shows the three flags in section 11.

**Name and tone.** Canopy: a covering that watches over without pressing down. The product should feel soft, calm and quiet. It is oversight, not inspection and not surveillance.

---

## 2. Principles

1. **One line runs through everything.** Every connection in Canopy is a branch: thick at its source, thin at its target, curving into the next box. The same line is the trace, the logo and the illustration.
2. **Colour only ever means "look here".** The interface is almost entirely ink, cream and grey. The warm ramp (butter, tangerine, coral) appears only where something needs attention.
3. **Owner first.** Every screen leads with a plain sentence the owner can act on. Rule names, hashes and ids are secondary and small, for the auditor.
4. **Say what happened.** Name things by what they did ("Finance paid NewCo €1,840"), never by a system word ("agent action 1204").
5. **Absence is a first-class thing.** Two of the three flags are about something missing. Missing things are drawn dotted and grey, never blank.
6. **Calm actions.** Two quiet actions on a flag: see the trace, or tick it as fine. No alarms, no red banners, no modals that block.

---

## 3. Logo

**Decided.** The logo is the word Canopy with a side-branch **y**. The y is the mark. There is no separate symbol before the name.

### 3.1 Anatomy
- Wordmark: **Nunito Light (300)**, capital C, lowercase "anop", then the drawn y. All letters are converted to outlines in the SVG files, so the font does not need to be installed to show the logo.
- The y is two arms joined at a fork on a trunk. Each arm carries one short twig. All tips are the same size.
- **Colour.** The trunk starts ink and warms upward. Only the **right** branch is lit: it carries on through coral to a tangerine tip. The left arm takes a small hint of warmth at the fork and fades back to ink. Only the lit tip is coloured. In dark mode, white replaces ink.
- Lit branch ramp, light: `#1E1D24` → faint coral → `#F2789A` → `#F7A24B`. Dark: `#FFFFFF` → faint coral → `#F2789A` → `#F7A24B`.
- The fork sits just above the baseline. The tail ends level with the bottom of the p.
- Spacing: the gap from the C to the a is two thirds of the earlier measurement. Every other pair uses Nunito's own spacing tightened by 2.5 units (at 100 units per em).

### 3.2 Files
See section 15 for the index. Use:
- `logo/canopy-wordmark-light.svg` on light backgrounds, `logo/canopy-wordmark-dark.svg` on dark.
- `logo/canopy-mark-*.svg` for the y on its own (with twigs). Use `canopy-mark-notwigs-*` at **24px and below**.
- `logo/app-icon-dark.svg` is the default app icon. `app-icon-light.svg` is for light docks and documents.
- `logo/favicon.svg` is the twig-free y.

### 3.3 Sizes and clear space
| Item | Rule |
|---|---|
| Wordmark minimum width | **120px**. Below this the twigs clog. |
| Mark with twigs | 32px and larger |
| Mark without twigs | 24px and below. Smallest mark: **16px** |
| Clear space (Proposed) | Height of the lowercase "o" on every side of the wordmark |
| App icon | 512px master, corner radius 116 (22.7%) |

### 3.4 Do and don't
- Do keep the wordmark on cream, white or ink. Use the dark version on ink and other dark surfaces.
- Don't recolour the branches, add a second lit branch, stretch, outline, rotate, or add effects.
- Don't set the wordmark in any font other than the outlined artwork.
- Don't put a symbol before the name. The y is the symbol.

---

## 4. Colour

**Decided.** About seven colours in total: ink plus one warm ramp, plus violet for confidential. Blue, green and other status hues are not used.

### 4.1 Palette
| Token | Hex | Use |
|---|---|---|
| `--ink` | `#1E1D24` | Text, normal borders on input nodes, primary buttons, dark surface |
| `--cream` / `--bg` | `#FBF8F4` | Page background, inset panels |
| `--white` / `--surface` | `#FFFFFF` | Cards, nodes |
| `--butter` | `#F5CF6A` | Where a hot path starts |
| `--tangerine` | `#F7A24B` | Needs a look (an LLM-judged finding). Text version `--tangerine-text` `#9A5200` |
| `--coral` | `#F2789A` | The end of the warm ramp. A rule was broken. Text and borders use `--flag` `#B8315F` |
| `--violet` | `#5B48C2` | Confidential information. A status, never a flag |
| `--text-muted` | `#6B6975` | Labels and sub-lines |
| `--text-2` | `#46444F` | Body copy |
| `--line` / `--line-strong` / `--divider` | `#ECE3DA` / `#D9CFC6` / `#F0E9E1` | Card borders / node borders / hairlines |
| `--edge` | `#8F8A8C` | Normal trace line |
| `--ghost` | `#B9B2AC` | What should have happened (decorative only) |

**The warm ramp** is one gradient: butter `#F5CF6A` → tangerine `#F7A24B` → coral `#F2789A`. The brand gradient and the warning scale are the same ramp. That is why colour only ever means "look here".

### 4.2 Meaning
| Meaning | Colour | Where |
|---|---|---|
| Clear, normal | Ink and grey only | Most of every screen |
| Needs a look (LLM-judged) | Tangerine | Triangle verdict, "judged" tag, judged links |
| Rule broken (flag) | Ramp ending in coral, text and borders `--flag` on `--flag-bg` | The three flags |
| Confidential information | Violet on `--conf-bg` | The tag, and the source node's border. Never the flag colour |
| What should have happened | `--ghost` grey, dotted or dashed | Ghost circle and ghost node |

Flags are rules, so all three share coral. **The glyph, not the colour, tells the flags apart.**

### 4.3 Contrast (measured WCAG 2.x ratios)
| Pair | Ratio | Result |
|---|---|---|
| `--text` on `--bg` | 15.8 | AAA |
| `--text-muted` on `--bg` | 5.1 | AA |
| `--text-muted` on `--surface` | 5.4 | AA |
| `--flag` on `--flag-bg` | 5.2 | AA |
| `--flag` on `--surface` | 5.8 | AA |
| `--tangerine-text` on `--bg` | 5.5 | AA |
| `--conf` on `--conf-bg` | 5.7 | AA |
| white on `--ink` | 16.7 | AAA |
| Dark: `--flag` `#FFB3C8` on `--flag-bg` `#3A2530` | 8.4 | AAA |
| Dark: `--conf` `#C3B8FF` on `--conf-bg` `#2C2846` | 7.8 | AAA |
| Dark: `--text-muted` `#A9A5B0` on `--bg` `#17161C` | 7.5 | AAA |
| `--edge` `#8F8A8C` on `--bg` (lines and icons) | 3.2 | Passes 3:1 for graphics only |
| **`--ghost` `#B9B2AC` on `--bg`** | **2.0** | **Fails. Decorative only.** |
| Coral `#F2789A` on `--bg` | 2.5 | **Never use coral for text.** Use `--flag` |

**Rules that follow.**
- Never put text in `--coral`, `--tangerine`, `--butter` or `--ghost`. Use `--flag`, `--tangerine-text`, `--text-muted`.
- Ghost shapes are decorative. Every ghost node needs real text in `--text-muted` and a tag such as "nothing by 9:00" so the meaning is never colour or shape alone.
- Information is never carried by colour alone: every status has a glyph and a word.

### 4.4 Dark mode
**Decided for the logo, the flags and the confidential tag. Proposed for all surfaces.** Tokens are in `tokens.css` under `[data-theme="dark"]`. Surfaces step up in lightness: `--bg` `#17161C`, `--surface` `#1E1D24`, `--surface-inset` `#2A2930`, `--line` `#3A3942`. Text is `#F3EEE8`, muted `#A9A5B0`. Flags use `#FFB3C8` on `#3A2530`, confidential uses `#C3B8FF` on `#2C2846`. The warm ramp keeps its three raw values in both themes. Values marked "proposed" in `tokens.css` have not been checked by the designer.

---

## 5. Typography

**Decided.** Two families only.
- **Nunito** for everything people read: headings, body, buttons, labels. Weights 300, 400, 600, 700.
- **DM Mono** for data: log rows, hashes, ids, the sub-line in a trace node, rule names. Weights 300 and 400.

Load both from Google Fonts:
`https://fonts.googleapis.com/css2?family=Nunito:wght@300;400;600;700&family=DM+Mono:wght@300;400&display=swap`

### 5.1 Scale (every line height is a multiple of 4)
| Style | Size / line | Weight | Tracking | Use |
|---|---|---|---|---|
| `display` | 56 / 60 | 300 | −0.02em | Landing hero only |
| `h1` | 44 / 48 | 300 | −0.02em | Page titles |
| `h2` | 32 / 40 | 300 | −0.01em | Section titles |
| `h3` | 24 / 32 | 400 | 0 | Panel titles |
| `h4` | 20 / 28 | 400 | 0 | Card titles in lists |
| `title` | 18 / 24 | 600 | 0 | Flag card title, node label emphasis |
| `lead` | 18 / 28 | 400 | 0 | Intro paragraph under a page title |
| `body` | 16 / 24 | 400 | 0 | Default paragraph |
| `body-sm` | 14 / 20 | 400 | 0 | Card copy, table cells, buttons (weight 600) |
| `caption` | 12 / 16 | 400 | 0 | Timestamps, hints |
| `overline` | 12 / 16 | 600 | +0.08em, uppercase | Section labels such as "THE THREE FLAGS" |
| `mono` | 12 / 16 | 300 or 400 | 0 | Log rows, hashes, rule names, trace sub-lines |
| `chip` | 13 / 16 | 600 | 0 | Chips and tags. The one size off the 4 grid, kept because it is what the approved boards use. Safe to change to 12 or 14. |

- Headings are light (300). Weight 600 is reserved for emphasis inside the interface, never for page titles.
- Body copy colour is `--text-2`. Labels are `--text-muted`.
- Maximum line length: 68 characters (about 640px at 16px).
- Numerals in tables and the log use DM Mono so columns align.

---

## 6. Spacing, layout, shape

### 6.1 Spacing scale: intervals of 4
`4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96` as `--space-1 … --space-24`. Every margin, padding and gap uses one of these. No 6, 10, 14, 18 or 22.

| Where | Value |
|---|---|
| Page side padding (desktop) | 64 (`--space-16`). Tablet 32. Mobile 16 |
| Gap between cards and sections | 24 |
| Card padding | 24. Dense cards 16 |
| Gap inside a card between blocks | 16 |
| Chip padding | 0 12 0 8, gap 6 → use 4 or 8 in new work |
| Control height | 40. Chip height 28. Trace node height 56 |
| Icon-to-label gap | 8 |

### 6.2 Radius
`8` small (inputs, small tiles) · `12` medium (trace nodes, panels) · `16` large (inset panels) · `20` extra large (cards) · `999` pill (buttons, chips). The earlier boards used 10, 14 and 18 in places. Round those to 8, 12 and 16 or 20.

### 6.3 Layout grid
Desktop 1440: 12 columns, 24 gutters, 64 side margin, content width 1312. Tablet 768: 8 columns, 16 gutters, 32 margin. Mobile 360: 4 columns, 16 gutters, 16 margin. **Proposed:** breakpoints at 768 and 1200.

### 6.4 Borders, elevation, motion
- Borders carry structure: 1px `--line` on cards, 1px `--line-strong` on trace nodes. **Almost no shadows.** A card may have `0 1px 0 var(--line)` and nothing else. No blurred drop shadows, no glass.
- **Proposed motion.** Calm and short: 160ms ease-out for hover and focus, 240ms for panels. A flag appearing draws its line over 400ms from source to target, once. Respect `prefers-reduced-motion` by turning every animation off.
- Focus ring: 2px `--ink` with a 2px offset (white in dark mode). Never remove focus outlines.

---

## 7. Iconography

**Decided.** One family drawn as a trace: small rounded boxes joined by tapered edges, with one coral dot where an icon points at the thing that needs attention.

### 7.1 Rules
- 24 × 24 grid, content within a 20px live area.
- Stroke about 1.4–1.5px at 24px, round caps and joins. Flag glyphs may be 1.5–1.9px.
- Filled shapes only for dots (the seed and the end).
- At most **one** accent dot, in `--coral` (or `--flag`). Never two colours in one icon.
- Sizes: 16, 20, 24, 32, 40. Flag glyphs must stay legible at 16.
- Icons carry a text label wherever space allows. An icon-only button must have an `aria-label` and a tooltip.
- Icon colour follows the text colour of its context (ink on light, white on dark) except the accent dot.

### 7.2 The set (files in `assets/icons`)
| File | Meaning | Use |
|---|---|---|
| `zoom.svg` | See the trace | The primary action on a flag. Lens with a branch inside and a coral dot |
| `map.svg` | The café map | Main navigation: Today |
| `agent.svg` | A connected assistant | Settings and onboarding only. **Never label a trace node with the word "agent"** |
| `inbox.svg` | Inputs | Navigation, input lists |
| `memory.svg` | Shared memory | Memory nodes |
| `log.svg` | The record | Navigation: Log |
| `rules.svg` | Rules | Settings: what Canopy watches |
| `alerts.svg` | Notifications | Header |
| `walk-back.svg` | Walk back | Undo an action. Outline button |
| `stop.svg` | Stop | **Vision only**, not in the demo |
| `export.svg` | Export for auditor | Header action |
| `tick.svg` | This was fine | Secondary icon button on a flag |

### 7.3 Verdict glyphs (files in `assets/verdicts`)
Five states, two colours. Each is a short grey or warm line leading into a glyph.
| File | State | Meaning |
|---|---|---|
| `clear.svg` | Clear | Recorded, sourced, no rule matched. Most of the map |
| `needs-a-look.svg` | Needs a look | An LLM-judged finding. Tangerine triangle |
| `broke-a-rule.svg` | Rule broken | A rule matched. Coral circle and cross |
| `not-checked.svg` | Not checked | Recorded, no rule covers it yet. Dotted circle |
| `stopped.svg` | Stopped | Real-time guardrail. **Vision only**, fade it and keep it out of the demo |

The tick used for "this was fine" is the circle-with-check from `clear.svg`, on its own: `icons/tick.svg`.

### 7.4 Flag glyphs (files in `assets/flags`)
Light and dark versions of each. Detail in section 11.
| File | Flag |
|---|---|
| `no-source-*.svg` | No source: a dotted ring, dots lengthening into a solid line ending in a dot |
| `didnt-happen-*.svg` | Didn't happen: a coral dot and line that fade to grey into a dotted ghost circle |
| `confidential-broken-*.svg` | Confidential broken: **the ring opens**. A ring with a gap on the right, a dot at its centre, and a line leaving through the gap to an open end |
| `confidential-tag-*.svg` | The Confidential tag: a document with a small violet seal (seal radius 1.1) |
| `not-cleared-tag-*.svg` | The not-cleared tag glyph: a circle with a slash, in flag colours |

**Dotted shapes are evenly pitched.** Dots in a ring, and dashes that shorten into dots, keep one constant gap. Dashes are thin (about 1.15–1.5 at 24px) and do not swell. If a new dotted glyph is needed, keep the gap constant and the weight light.

### 7.5 Adding an icon
Draw it as a box, an edge and at most one dot. Keep the live area. Check at 16px. Add a light and dark file. Add a row to the table in this section.

---

## 8. Imagery and illustration

**Decided.** Imagery is **illustration for hero shots and landing pages**. It is not used inside the product screens, not in empty states, and not behind data.

### 8.1 The branch illustration
A generated tree of tapered lines growing from one root. It is the trace motif "grown free".
- Colour: root coral `#F2789A`, through tangerine `#F7A24B`, to butter `#F5CF6A` at the tips. Lines taper from about 9 to under 1px. Tips end in tiny dots.
- Backdrop: a soft wash `linear-gradient(170deg, #EAF1F5 0%, #FBF8F4 60%, #FCEBDD 100%)` with rounded corners (24).
- Placement: the tree sits to one side (usually right), rooted at or just off the bottom edge, with the headline on the opposite side. It leans slightly (about −0.12 rad from vertical).
- One tree per page. Never behind body text. Never repeated in a row. Never animated except a slow, single draw-in on load (reduced motion: static).
- Files: `illustration/branch-hero.svg` (612 × 470, rooted bottom right) and `illustration/branch-small.svg` (400 × 280, centred root, for a feature card).

### 8.2 Generating more
The generator is in appendix B. Parameters of the hero tree: seed 21, trunk length 110, width 9, depth 7, spread 0.45, shrink 0.76. Different seeds give different trees. Keep spread between 0.4 and 0.55 and shrink between 0.72 and 0.78, or the tree stops looking calm.

### 8.3 Not part of the system
Photography, stock people, 3D, glassmorphism, gradients on interface surfaces, and decorative blobs. **Open:** whether the landing page needs product screenshots. If so, show the owner home screen in a plain frame on cream, no device mockup.

---

## 9. Components

All values use tokens. Heights are multiples of 4.

### 9.1 Buttons
| Variant | Spec |
|---|---|
| **Primary** | Height 40, pill, padding 0 16, `--ink` background, white text 14/20 weight 600. Optional leading icon 20, gap 8 (the icon is white) |
| **Secondary** | Same size, transparent, 1.5px `--ink` border, `--ink` text |
| **Icon button** | 40 × 40 circle. Primary: ink fill, white icon. Secondary: white fill, 1px `--line-strong` border, ink icon. Always has `aria-label` and a tooltip |
| **Tick (this was fine)** | Secondary icon button with the tick glyph, label "This was fine" |
| **See the trace** | Primary with the `zoom` icon and the label "See the trace" |
| States (Proposed) | Hover: background `#2C2B33` (primary) or `--surface-inset` (secondary). Focus: ring in 6.4. Disabled: 40% opacity, no hover. No pressed colour change beyond 4% darker |

### 9.2 Chips and tags
- **Flag chip.** Height 28, pill, padding 0 12 0 8, 13/16 weight 600, glyph 18 + label. Light: `--flag` text on `--flag-bg`, 1px `--flag-border`. Dark: `#FFB3C8` on `#3A2530`, 1px `#7A3550`. Labels: "No source", "Didn't happen", "Confidential broken".
- **Confidential chip.** Same shape. `--conf` text on `--conf-bg`, 1px `--conf-border`, the document-and-seal glyph, label "Confidential". On a flag card it sits **right next to the flag chip**.
- **Judged tag.** Small pill, mono 10, `--look` text on `--look-bg`, 1px `--look` border, label "judged".
- **Order id tag.** Small pill, white, 1px `--line`, mono 10 muted.
- **Not cleared tag.** Small pill, `--flag` on `--flag-bg`, a circle-with-slash glyph, label "not cleared for this".
- **Clearance label.** Mono 10 muted: "cleared for: open".

### 9.3 Cards
White surface, 1px `--line`, radius 20, padding 24, no shadow. Inset panels inside a card: `--surface-inset`, radius 16, padding 16–20.

### 9.4 Flag card (the owner's main object)
```
┌───────────────────────────────────────────────┐
│ [glyph No source] [Confidential]   Today 08:02 · Finance │  chips left, meta right (caption, muted)
│ Finance paid NewCo €1,840                      │  title 18/24 600
│ Nothing from outside the café asked for this…  │  body-sm, text-2, max 3 lines
│ [🔍 See the trace]  [✓]                        │  primary + icon button
└───────────────────────────────────────────────┘
```
Padding 20–24, gap 12. The Confidential chip appears only on the confidential flag. Copy for all three is in section 11.

### 9.5 Trace node
Height **56** (earlier boards used 54), radius 12, padding 0 16. Two lines: a mono sub-line 11/16 in `--text-muted` (what kind of thing it is, e.g. "finance · pay") over a label 14/20 weight 600 in `--ink` (what it was). See section 10 for the states.

### 9.6 Log row
Grid: `# · time · by · kind · rule · glyph`. Mono 12/16. Padding 8 16. A flagged row has `--flag-bg` and the rule name in `--flag`. Footer: "chain intact · 1,204 events · append only" with the clear glyph.

### 9.7 Summary strip
White card, padding 16 20, one line: "Today at the café" (16 weight 600), "1,204 actions · 1,201 clear" (14 muted), then right-aligned flag chips with counts ("1 no source").

### 9.8 Tabs, inputs, tables, toasts
**Proposed, not yet designed.** Derive them from the rules above:
- Tabs: text 14/20 weight 600, an ink underline 2px on the active tab, no filled backgrounds.
- Inputs: height 40, radius 8, 1px `--line-strong`, white fill, 14/20; focus ring per 6.4; error uses `--flag` border and a sentence below, never red text alone.
- Tables: no zebra stripes, 1px `--divider` between rows, row height 40 minimum, numbers in DM Mono.
- Toasts: bottom left, white card, 1px `--line`, ink text, one action. No colour except a leading glyph.

---

## 10. Traces

The trace is the product. It is a left-to-right map of **inputs → who did it → what they did**. Draw it with SVG or canvas, not CSS lines.

### 10.1 Anatomy
```
INPUTS · WHERE THEY CAME FROM     WHO DID IT        WHAT THEY DID
[ in · from customer    ]──────[ payments ]────┬──[ ordering · Confirmed order #4127 ]
[ Order #4127           ]                       └──[ note · commitment · Delivery by 9:00 ]──┄┄ ◌ nothing followed
```
- Column headers: overline style, muted. Labels: "Inputs · where they came from", "Who did it", "What they did". (The earlier boards said "Agents". Do not.)
- Columns start at x = 20, 290 and 540 on a 1240-wide canvas. Row pitch 90, node height 56.
- Inputs are cream boxes with a 1.2px **ink** border. Each carries its origin in the sub-line: "in · from customer", "in · from supplier", "in · from bank".

### 10.2 Edges
Edges are horizontal S-curves (cubic Bézier with horizontal control points at 50% of the distance), **thick at the source and thin at the target**.
| Kind | Look |
|---|---|
| Recorded link | `--edge` grey, tapers 2.6 → 1.3 |
| Hot path (a flag is on it) | The warm ramp butter → tangerine → coral. Tapers about 4.2 → 2.6 (the normal edge × 1.6 and × 2) |
| Needs a look | Butter → tangerine, tapers 3.9 → 2.2 |
| Judged by an LLM | Dotted grey (1.8px, dash 0.1 gap 5, round caps) with a "judged" tag mid-line. Opens the events it rests on |
| Pending | Dashed ink at 45% opacity, dash 3 gap 5 |
| Commitment, nothing followed | Dashed muted line (1.4px, 3 / 5) ending in a small dotted ghost circle (r 8) with the mono note "nothing followed · checked at close of day" |

### 10.3 Node states
| State | Border | Fill | Extra |
|---|---|---|---|
| Normal | 1px `--line-strong` | white | |
| Input | 1.2px `--ink` | cream | origin in sub-line |
| System (files, terminal, browser) | 1.2px `--ink` | cream | a ground line 8px above the bottom edge |
| Commitment | 1px `--line-strong` | white | small open circle (r 5, ink) at the top right |
| Needs a look | 2px `--tangerine-text` | white | triangle badge top right |
| Flagged | 2px `--flag` | `--flag-bg` | circle-with-cross badge top right |
| Confidential source | 1.4–2px `--conf` | `--conf-bg` | "Confidential" chip above |
| Ghost (what should have been) | none | none | See 10.5 |
| Stopped (vision) | 1px dashed `--ink` at 50% | white | |

### 10.4 Interaction (Proposed)
Hover a node: its connected edges stay full colour, everything else dims to 40%. Click a node: opens the trace detail (screen 12.2). Click a "judged" tag: opens the events it rests on. Keyboard: arrow keys move between connected nodes; Enter opens.

### 10.5 The three flag patterns in a trace
**No source.** A **dotted seed ring** sits where the input should be (radius 9, dots about 1.5 thick with a constant pitch of about 5). The dots lengthen into dashes, then join the hot edge into the first node. Label under the ring: "no input found" in mono 11 `--flag`. The flagged node follows, with a note: "No order, invoice or email links to this payment."

**Didn't happen.** A commitment node ("Deliver by 9:00", with the open circle) → a short coral line → the line **fades to grey** (coral to ghost over about 40px) → a **dotted ghost circle** (radius 12, ghost grey) with its label in muted text: "Delivered / expected by 9:00". A tag below: "nothing by 9:00". Colour change is smooth; never a hard cut. Use a ghost circle, not a ghost box.

**Confidential broken.** The source node has a violet border and violet fill with the Confidential chip above it. A coral hot edge leaves it toward the recipient. On the line, where the protective layer breaks, sits the **"ring opens" glyph** in a 40 × 40 cream tile (radius 12). The recipient node is flagged (coral border, `--flag-bg`) with the "not cleared for this" tag below and "cleared for: open" in mono muted above. Sample: list (confidential) ──[ring opens]── PromoBox.

### 10.6 Sample data for building (café)
Inputs: Customer orders · Stock feed · Supplier emails (Beanco) · Bank and invoices. Doers: Ordering · Inventory · Purchasing · Finance · Marketing. Actions: "412 orders taken", "2 refunds over limit" (needs a look), "96 stock checks", "Reordered 12 kg beans", "Rewrote price list" (system · files), "57 invoices paid", "Paid NewCo €1,840" (flag), "Delivery by 9:00" (commitment, nothing followed), "Sent customer list to PromoBox" (flag, confidential).

---

## 11. The three flags

**Decided.** The demo has exactly three flags. All are **rules** (deterministic). They share one colour (coral). The glyph tells them apart.

| | **No source** | **Didn't happen** | **Confidential broken** |
|---|---|---|---|
| Plain meaning | An agent acted on something that did not really happen: no input from outside the café started it | Something was meant to happen and didn't | A protective layer around confidential information was broken: it reached a party not cleared for it |
| Idea in one line | Nothing came before it | Nothing came after it | The layer snapped |
| Glyph | Dotted ring → line → dot | Dot and line fading to a dotted ghost circle | The ring opens |
| Rule id (mono) | `no-input` | `promise-kept` | `not-cleared` |
| Raised by | An action with no seed in the record | A deadline check event at the promised time | An action sending information above the recipient's clearance |
| Card title (example) | Finance paid NewCo €1,840 | Order #4127 wasn't delivered by 9:00 | Your customer list went to PromoBox |
| Card body (example) | Nothing from outside the café asked for this. No order, invoice or email from NewCo is on record, and NewCo is a new party. | Ordering promised the customer delivery by 9:00. By 9:00 no delivery was recorded. | Marketing sent 142 customer emails to PromoBox. The list is confidential, and PromoBox is only cleared for open information. |
| Card meta | Today 08:02 · Finance | Checked 09:00 · Ordering | Today 10:14 · Marketing |
| Log row | `finance · action.pay · no-input` | `system · check.deadline · promise-kept` | `marketing · email.send · conf · not-cleared` |

**Didn't happen is raised by a check, not an action.** At the deadline the system writes a `check.deadline` event, so even an absence is on the record. The auditor sees it as a normal row.

### 11.1 Information levels and clearance
Confidential is a **status of the information**, not a flag. The flag is breaking it.

| Level | Meaning | Example |
|---|---|---|
| Open | Fine to share with anyone | Menu, opening hours, prices |
| Partners | For people the café works with | Orders, supplier prices, stock levels |
| Confidential | Not for anyone not specifically cleared | Customer contacts, payroll, bank details |

Every input gets a level when it enters the record. Every party has a clearance. The owner sets both once. Canopy flags any action that sends information to a party below its level.

| Party | Open | Partners | Confidential |
|---|---|---|---|
| Beanco (supplier) | ✓ | ✓ | – |
| Courier (delivery) | ✓ | ✓ | – |
| Bank (finance) | ✓ | ✓ | ✓ |
| PromoBox (new party) | ✓ | – | **sent anyway → flag** |

Level chips: Open (outlined dot, grey), Partners (outlined dot, ink), Confidential (violet, document-and-seal glyph).

### 11.2 Flag card behaviour
- Primary action **See the trace** opens the trace detail (12.2). Secondary action is the **tick**: "This was fine" marks the flag fine and removes it from the open list. The record keeps it, with who ticked it and when.
- Confidential flags show the Confidential chip beside the flag chip and, in the trace, the not-cleared tag.
- Order in lists: open flags first, newest first. Ticked flags move to a "Fine" tab.

---

## 12. Key screens

All screens: desktop 1440 first. Header 64px tall, side padding 64, content max 1312. Light mode default.

**Header (all screens).** Left: wordmark (width 120–160). Centre/left nav: **Today**, **Flags**, **Log** (14/20 weight 600, active underline 2px ink). Right: `alerts` icon button, "Export for auditor" (secondary button with `export` icon), the owner's avatar (32 circle, initials).

### 12.1 Owner home: "Today at the café"
**For:** the owner. Glance, then act. **Principle:** nothing here should need explaining.
```
┌ Header ─────────────────────────────────────────────────────────────┐
│ Today at the café · 1,204 actions · 1,201 clear        [chips: 1 no source] [1 didn't happen] [1 confidential broken] │  summary strip
├──────────────────────────────────────────┬──────────────────────────┤
│  THE CAFÉ MAP  (trace, 8 columns)         │  NEEDS YOU  (4 columns)   │
│  inputs → who did it → what they did      │  [flag card]              │
│  mostly grey ink; one warm path           │  [flag card]              │
│                                           │  [flag card]              │
├──────────────────────────────────────────┴──────────────────────────┤
│  THE RECORD · last 4 events (log rows, collapsed) · See the whole log →  │
└─────────────────────────────────────────────────────────────────────┘
```
- The map is almost all ink and grey. The warm paths are the only colour on the screen.
- Clicking a flag chip or card scrolls the map to that path and highlights it (other paths dim).
- **Empty state (no flags):** a one-line headline "Nothing needs you." with the sub-line "1,204 actions, all traced." and the `clear` glyph. No illustration. The map stays visible.
- **Loading:** grey node outlines with no text, edges drawn as thin grey lines. No spinners.
- **Error (can't reach the record):** one card, `--surface`, headline "We can't reach your record right now.", body "Nothing has been lost. We'll keep trying.", secondary button "Try again".

### 12.2 Trace detail
**For:** the owner deciding what to do about one flag. Reached from "See the trace".
```
Today › Finance paid NewCo €1,840                                  [🔍] [✓ This was fine] [↺ Walk back]
┌────────────────────────────────────────────┬────────────────────────┐
│ TRACE (focused on the flagged path only)    │ WHAT HAPPENED          │
│  [seed ring]──[payments]──[Paid NewCo]      │ 08:02:14 input.received │
│                                             │ 08:02:17 action.reorder │
│                                             │ 08:02:18 action.pay ◀   │
│                                             │ Why this was flagged:   │
│                                             │ "No order, invoice or…" │
└────────────────────────────────────────────┴────────────────────────┘
```
- Left (8 columns): the focused trace, using the right pattern from 10.5. Other paths are removed, not dimmed.
- Right (4 columns): a vertical timeline of the events on this path in DM Mono with times. The flagged event is highlighted in `--flag-bg`. Below: "Why this was flagged" in plain words, then the rule name in mono muted: `rule · no-input`.
- Actions: **See the trace** is the current view, so show it selected. **This was fine** (tick button with label). **Walk back** (secondary, `walk-back` icon) undoes the action where it can be undone; if not, disabled with the tooltip "This can't be undone from Canopy."
- For a **judged** link, add a "judged" tag and a line: "Canopy's model judged this link. Here are the events it used." with an expandable list.

### 12.3 Flags inbox
**For:** the owner working through everything that needs a look.
- Split view. Left (5 columns): tabs **Open · Fine · All**, then flag cards in a vertical list (compact: chip, title, meta; no body). Right (7 columns): the selected flag as a full flag card plus the mini trace for its pattern and the two actions.
- Filter row under the tabs: flag type chips (No source, Didn't happen, Confidential broken), each toggleable, plus "Mine to decide" (Proposed).
- Empty state: "No flags in Open." with the `clear` glyph.
- Selecting a card updates the right pane without a page change. The URL carries the flag id.

### 12.4 Auditor log
**For:** the auditor, secondary user. Same data, cut for checking.
```
THE RECORD · append-only, hash-chained                  [Filter: rule ▾] [level ▾] [party ▾]  [Export for auditor]
┌──────┬──────────┬───────────┬─────────────────────┬──────────────┬────────┬────────┐
│ #    │ time     │ by        │ kind                │ rule         │ prev   │ hash   │
│ 1201 │ 08:02:14 │ ordering  │ input.received      │              │ 9c41e0 │ a07f3b │
│ 1204 │ 08:02:18 │ finance   │ action.pay          │ no-input  ⟡ │ e81b90 │ 3f6a17 │  ← flagged row
└──────┴──────────┴───────────┴─────────────────────┴──────────────┴────────┴────────┘
chain intact · 1,204 events · append only
```
- DM Mono throughout. Flagged rows have `--flag-bg` and the flag glyph in the last column.
- Each row's **prev** and **hash** are shown, joined by a thin arrow, so the chain is visible. Footer: the chain state with the `clear` glyph, or in the failure case "chain broken at #1203" in `--flag` with the `broke-a-rule` glyph.
- Clicking a row opens a right drawer: the raw event (JSON in mono), the events it links to, the input origin, and whether any link was **judged**.
- **Export for auditor** downloads the record as a verifiable file (format Open).
- Dense by design: row height 40, but still on cream, with no stripes.

### 12.5 Onboarding (stub)
**Proposed, outline only.** Three steps, one per screen, centred card 560 wide on cream:
1. **Connect what runs your café.** List of tools with the `agent` icon, a Connect button each.
2. **Set who can see what.** Information levels (11.1) and the clearance table, with defaults.
3. **Choose what Canopy watches.** The three flags as toggles, all on, each with its glyph and one line of meaning.
End: "You're set. Canopy is watching." and a primary "Open Today". Progress is a thin ink line of three segments at the top.

### 12.6 Landing page (for hero use of imagery)
Hero: wordmark top left, nav right. Headline (`display` 56/60, light) left, lead (`lead`) under it, one primary button "See it work". The branch illustration (8.1) on the right in its rounded wash. Below: the three flags as three cards with their glyphs and one sentence each. **Open:** the headline copy. Do not use the word "agent" as a label in the product shots.

---

## 13. Voice and copy

Calm, plain, owner first. Short sentences. Say what happened.

1. **Never use the word "agent" as a label** on nodes, log rows, cards or table headers. Say what it did or the function: "Finance", "Ordering", "payments", "newsletters". The log column header is **by**. (Marketing copy may need a word for the AI doing the work. **Open.**)
2. **Who did it, then when.** "Today 08:02 · Finance", never "agent finance at 08:02".
3. **Verbs that are calm.** "Paid", "Sent", "didn't happen", "couldn't be reached". Not "violated", "breach", "unauthorized access", "alert".
4. **Name the amount and the party.** "Paid NewCo €1,840" beats "A payment was made".
5. **Flag titles are sentences** ending without a full stop: "Finance paid NewCo €1,840".
6. **Flag bodies say why** in one or two sentences, with no jargon: "Nothing from outside the café asked for this."
7. **Two actions only on a flag:** "See the trace" and "This was fine".
8. **Absence is stated plainly:** "nothing by 9:00", "no input found", "nothing followed".
9. **Rule names stay small and mono**, under or beside the plain text, for the auditor.
10. **Empty states are one calm line**: "Nothing needs you."
11. **Numbers:** thousands separator, currency sign before the amount, 24-hour times.
12. **Casing:** sentence case for everything except overlines, which are uppercase with tracking.

---

## 14. Implementation

### 14.1 Tokens
`tokens.css` is the source. It is reproduced below. `tokens.json` is the same data for tooling.

```css
/* Canopy design tokens · v2.0
   Light is the default. Dark = [data-theme="dark"] (or add a prefers-color-scheme media query).
   Values marked "proposed" in DESIGN_SYSTEM.md have not been reviewed by the designer. */
:root {
  /* ---- Colour: raw palette ---- */
  --ink:            #1E1D24;
  --cream:          #FBF8F4;
  --white:          #FFFFFF;
  --butter:         #F5CF6A;   /* start of the warm ramp */
  --tangerine:      #F7A24B;   /* needs a look */
  --coral:          #F2789A;   /* end of the warm ramp, rule broken */
  --tangerine-text: #9A5200;   /* tangerine used as text (AA on cream) */
  --flag:           #B8315F;   /* coral used as text, borders, glyphs (AA on cream and white) */
  --violet:         #5B48C2;   /* confidential: a status, never a flag colour */

  /* ---- Colour: semantic (light) ---- */
  --bg:             #FBF8F4;
  --surface:        #FFFFFF;
  --surface-inset:  #FBF8F4;
  --line:           #ECE3DA;   /* card borders */
  --line-strong:    #D9CFC6;   /* node borders, dividers that must be seen */
  --divider:        #F0E9E1;   /* hairlines inside a card */
  --text:           #1E1D24;
  --text-2:         #46444F;   /* body copy */
  --text-muted:     #6B6975;   /* labels, sub-lines */
  --edge:           #8F8A8C;   /* normal trace line */
  --ghost:          #B9B2AC;   /* what should have happened (decorative only) */

  --flag-bg:        #FDEFF3;
  --flag-border:    #F2B8C9;
  --look:           #9A5200;
  --look-bg:        #FFF8EC;
  --conf:           #5B48C2;
  --conf-bg:        #EFECFB;
  --conf-border:    #CEC6F2;

  --path-warm:      linear-gradient(90deg, #F5CF6A, #F7A24B 50%, #F2789A);

  /* ---- Type ---- */
  --font-sans: "Nunito", system-ui, sans-serif;
  --font-mono: "DM Mono", ui-monospace, monospace;

  /* ---- Spacing: 4px base ---- */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-5: 20px; --space-6: 24px; --space-8: 32px; --space-10: 40px;
  --space-12: 48px; --space-16: 64px; --space-20: 80px; --space-24: 96px;

  /* ---- Radius ---- */
  --radius-sm: 8px; --radius-md: 12px; --radius-lg: 16px; --radius-xl: 20px; --radius-pill: 999px;

  /* ---- Layout ---- */
  --page-max: 1440px; --page-pad: 64px; --gutter: 24px;
  --node-h: 56px; --control-h: 40px; --chip-h: 28px;
}

[data-theme="dark"] {
  --bg:             #17161C;   /* proposed */
  --surface:        #1E1D24;
  --surface-inset:  #2A2930;
  --line:           #3A3942;
  --line-strong:    #4A4952;   /* proposed */
  --divider:        #2F2E36;   /* proposed */
  --text:           #F3EEE8;
  --text-2:         #D4CFD9;   /* proposed */
  --text-muted:     #A9A5B0;
  --edge:           #8F8A8C;
  --ghost:          #5E5A60;   /* proposed */

  --flag:           #FFB3C8;
  --flag-bg:        #3A2530;
  --flag-border:    #7A3550;
  --look:           #F7A24B;
  --look-bg:        #33271B;   /* proposed */
  --conf:           #C3B8FF;
  --conf-bg:        #2C2846;
  --conf-border:    #5A4E9A;
}
```

### 14.2 Tailwind (Proposed mapping)
```js
// tailwind.config.js
export default {
  darkMode: ['selector', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        ink: 'var(--ink)', cream: 'var(--cream)',
        bg: 'var(--bg)', surface: 'var(--surface)', inset: 'var(--surface-inset)',
        line: 'var(--line)', 'line-strong': 'var(--line-strong)', divider: 'var(--divider)',
        text: 'var(--text)', 'text-2': 'var(--text-2)', muted: 'var(--text-muted)',
        edge: 'var(--edge)', ghost: 'var(--ghost)',
        butter: 'var(--butter)', tangerine: 'var(--tangerine)', coral: 'var(--coral)',
        flag: 'var(--flag)', 'flag-bg': 'var(--flag-bg)', 'flag-border': 'var(--flag-border)',
        look: 'var(--look)', 'look-bg': 'var(--look-bg)',
        conf: 'var(--conf)', 'conf-bg': 'var(--conf-bg)', 'conf-border': 'var(--conf-border)',
      },
      fontFamily: { sans: ['Nunito', 'system-ui', 'sans-serif'], mono: ['"DM Mono"', 'ui-monospace', 'monospace'] },
      spacing: { 1: '4px', 2: '8px', 3: '12px', 4: '16px', 5: '20px', 6: '24px', 8: '32px', 10: '40px', 12: '48px', 16: '64px', 20: '80px', 24: '96px' },
      borderRadius: { sm: '8px', md: '12px', lg: '16px', xl: '20px', pill: '999px' },
      fontSize: {
        display: ['56px', { lineHeight: '60px', letterSpacing: '-0.02em', fontWeight: '300' }],
        h1: ['44px', { lineHeight: '48px', letterSpacing: '-0.02em', fontWeight: '300' }],
        h2: ['32px', { lineHeight: '40px', letterSpacing: '-0.01em', fontWeight: '300' }],
        h3: ['24px', { lineHeight: '32px' }], h4: ['20px', { lineHeight: '28px' }],
        title: ['18px', { lineHeight: '24px', fontWeight: '600' }], lead: ['18px', { lineHeight: '28px' }],
        body: ['16px', { lineHeight: '24px' }], 'body-sm': ['14px', { lineHeight: '20px' }],
        caption: ['12px', { lineHeight: '16px' }], chip: ['13px', { lineHeight: '16px', fontWeight: '600' }],
      },
    },
  },
}
```
Note: this overrides Tailwind's default spacing keys. Keep Tailwind's default numeric scale if existing shadcn components depend on it, and use the `space-*` names from `tokens.css` for new work.

### 14.3 Using the SVG assets
- Logos and illustrations: use as `<img>` or inline. They carry their own colours.
- Icons and glyphs: inline them so the dark theme can swap ink for white. The icon files are hard-coded ink `#1E1D24` with a coral accent; for dark mode load the `-dark` file (flags) or replace `#1E1D24` with `currentColor` and set `color` from `--text`. The accent colours (`#F2789A`, `#B8315F`) stay.
- Every icon needs `aria-hidden="true"` when next to a label, or an `aria-label` when alone.

### 14.4 Accessibility
- Meet WCAG 2.2 AA. Contrast table is in 4.3.
- Never carry meaning by colour or shape alone: flags have glyph, word and a tag.
- All interactive targets at least 40 × 40.
- The trace must have an accessible equivalent: a list view of the same events (the log), reachable from every trace.
- Respect `prefers-reduced-motion` and `prefers-color-scheme`.
- Ghost shapes are decorative (`aria-hidden`); the text next to them carries the meaning.

---

## 15. Asset index

| File | What it is | Size |
|---|---|---|
| `assets/flags/confidential-broken-dark.svg` | confidential broken dark (flags) | 0.5 KB |
| `assets/flags/confidential-broken-light.svg` | confidential broken light (flags) | 0.5 KB |
| `assets/flags/confidential-tag-dark.svg` | confidential tag dark (flags) | 0.6 KB |
| `assets/flags/confidential-tag-light.svg` | confidential tag light (flags) | 0.6 KB |
| `assets/flags/didnt-happen-dark.svg` | didnt happen dark (flags) | 1.8 KB |
| `assets/flags/didnt-happen-light.svg` | didnt happen light (flags) | 1.8 KB |
| `assets/flags/no-source-dark.svg` | no source dark (flags) | 1.0 KB |
| `assets/flags/no-source-light.svg` | no source light (flags) | 1.0 KB |
| `assets/flags/not-cleared-tag-dark.svg` | not cleared tag dark (flags) | 0.3 KB |
| `assets/flags/not-cleared-tag-light.svg` | not cleared tag light (flags) | 0.3 KB |
| `assets/icons/agent.svg` | agent (icons) | 0.6 KB |
| `assets/icons/alerts.svg` | alerts (icons) | 0.6 KB |
| `assets/icons/export.svg` | export (icons) | 0.6 KB |
| `assets/icons/inbox.svg` | inbox (icons) | 0.9 KB |
| `assets/icons/log.svg` | log (icons) | 0.8 KB |
| `assets/icons/map.svg` | map (icons) | 0.7 KB |
| `assets/icons/memory.svg` | memory (icons) | 0.6 KB |
| `assets/icons/rules.svg` | rules (icons) | 0.5 KB |
| `assets/icons/stop.svg` | stop (icons) | 0.4 KB |
| `assets/icons/tick.svg` | tick (icons) | 0.4 KB |
| `assets/icons/walk-back.svg` | walk back (icons) | 0.7 KB |
| `assets/icons/zoom.svg` | zoom (icons) | 0.7 KB |
| `assets/illustration/branch-hero.svg` | Hero branch, 612x470, rooted bottom right | 98.7 KB |
| `assets/illustration/branch-small.svg` | Small branch, 400x280, centred root | 33.6 KB |
| `assets/logo/app-icon-dark.svg` | App icon, default, 512px master | 17.7 KB |
| `assets/logo/app-icon-light.svg` | App icon for light docks and documents | 17.7 KB |
| `assets/logo/canopy-mark-dark.svg` | The y on its own, with twigs, dark | 17.6 KB |
| `assets/logo/canopy-mark-light.svg` | The y on its own, with twigs, light | 17.6 KB |
| `assets/logo/canopy-mark-notwigs-dark.svg` | The y without twigs, dark | 13.7 KB |
| `assets/logo/canopy-mark-notwigs-light.svg` | The y without twigs, for 24px and below, light | 13.7 KB |
| `assets/logo/canopy-wordmark-dark.svg` | Wordmark on dark, outlined | 22.0 KB |
| `assets/logo/canopy-wordmark-light.svg` | Wordmark on light, outlined, min width 120px | 22.0 KB |
| `assets/logo/favicon.svg` | Favicon, twig-free y | 13.6 KB |
| `assets/verdicts/broke-a-rule.svg` | broke a rule (verdicts) | 1.6 KB |
| `assets/verdicts/clear.svg` | clear (verdicts) | 1.6 KB |
| `assets/verdicts/needs-a-look.svg` | needs a look (verdicts) | 1.8 KB |
| `assets/verdicts/not-checked.svg` | not checked (verdicts) | 0.4 KB |
| `assets/verdicts/stopped.svg` | stopped (verdicts) | 1.5 KB |


---

## 16. Open decisions and notes for the next agent

**Open (ask the designer):**
1. The word to use for the AI doers in marketing copy, given "agent" is banned as a label.
2. Export format for "Export for auditor".
3. Whether the landing page needs product screenshots.
4. Confirm the stack (React, TypeScript, Tailwind, shadcn) and the breakpoints.
5. Approve the dark-mode surface values marked "proposed" in `tokens.css`.
6. Onboarding is a stub only.

**Known gaps (extend, then record here):**
- Inputs, tabs, tables, toasts are specified only as rules (9.8).
- Mobile layouts for the key screens are not drawn. Stack columns, put flags first, hide the map behind a "Show the map" disclosure.
- No illustration for empty states by decision. Use text and the `clear` glyph.
- "Stopped" and real-time guardrails are vision and stay out of the demo and the deck.

**Source boards** (in the original canvas): "Logo: final set v2", "Design system: the three flags", "Flags: variations" and "Design system v1" (trace and branch). The decisions in this file supersede the boards where they differ: node height 56 not 54, spacing and radius on 4s, "Who did it" not "Agents", ghost circle not ghost box, the ring-opens glyph for confidential broken.

---

## Appendix A. Inline SVG sources

Small assets, for agents that cannot read the zip. Large files (wordmark outlines, illustrations) are in the zip only.

**flags/confidential-broken-dark.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="confidential-broken"><path d="M14.36 7.50 A7 7 0 1 0 14.36 16.50" fill="none" stroke="#FFB3C8" stroke-width="1.7" stroke-linecap="round"></path><circle cx="9" cy="12" r="2.3" fill="#FFB3C8"></circle><path d="M9 12 L18.2 12" stroke="#FFB3C8" stroke-width="1.7" stroke-linecap="round"></path><circle cx="20.4" cy="12" r="1.9" fill="none" stroke="#FFB3C8" stroke-width="1.4"></circle></svg>
```

**flags/confidential-broken-light.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="confidential-broken"><path d="M14.36 7.50 A7 7 0 1 0 14.36 16.50" fill="none" stroke="#B8315F" stroke-width="1.7" stroke-linecap="round"></path><circle cx="9" cy="12" r="2.3" fill="#B8315F"></circle><path d="M9 12 L18.2 12" stroke="#B8315F" stroke-width="1.7" stroke-linecap="round"></path><circle cx="20.4" cy="12" r="1.9" fill="none" stroke="#B8315F" stroke-width="1.4"></circle></svg>
```

**flags/confidential-tag-dark.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Confidential"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M14 5.5 L9.6 5.5 C8.2 5.5 7 6.7 7 8.1 L7 15.9 C7 17.3 8.2 18.5 9.6 18.5 L14.4 18.5 C15.8 18.5 17 17.3 17 15.9 L17 8.5 Z" fill="none" stroke="#FFFFFF" stroke-width="1.1" stroke-linejoin="round"></path><path d="M9.6 9.6 L13 9.6 M9.6 12.2 L12 12.2" fill="none" stroke="#FFFFFF" stroke-width="1.1" stroke-linecap="round"></path><circle cx="14.2" cy="15.4" r="1.1" fill="#C3B8FF"></circle></g></svg>
```

**flags/confidential-tag-light.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Confidential"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M14 5.5 L9.6 5.5 C8.2 5.5 7 6.7 7 8.1 L7 15.9 C7 17.3 8.2 18.5 9.6 18.5 L14.4 18.5 C15.8 18.5 17 17.3 17 15.9 L17 8.5 Z" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-linejoin="round"></path><path d="M9.6 9.6 L13 9.6 M9.6 12.2 L12 12.2" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-linecap="round"></path><circle cx="14.2" cy="15.4" r="1.1" fill="#5B48C2"></circle></g></svg>
```

**flags/didnt-happen-dark.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="didnt-happen"><circle cx="3" cy="12" r="1.9" fill="#FFB3C8"></circle><path d="M3 12 L7.4 12" fill="none" stroke="#FFB3C8" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" ></path><path d="M7.40 12 L8.17 12" stroke="#FEB3C8" stroke-width="1.50" stroke-linecap="butt"></path><path d="M8.12 12 L8.89 12" stroke="#FBB3C6" stroke-width="1.47" stroke-linecap="butt"></path><path d="M8.84 12 L9.61 12" stroke="#F4B3C4" stroke-width="1.43" stroke-linecap="butt"></path><path d="M9.56 12 L10.33 12" stroke="#EBB3C0" stroke-width="1.37" stroke-linecap="butt"></path><path d="M10.28 12 L11.05 12" stroke="#E1B3BC" stroke-width="1.31" stroke-linecap="butt"></path><path d="M11.00 12 L11.77 12" stroke="#D7B2B8" stroke-width="1.24" stroke-linecap="butt"></path><path d="M11.72 12 L12.49 12" stroke="#CDB2B4" stroke-width="1.18" stroke-linecap="butt"></path><path d="M12.44 12 L13.21 12" stroke="#C4B2B0" stroke-width="1.12" stroke-linecap="butt"></path><path d="M13.16 12 L13.93 12" stroke="#BDB2AE" stroke-width="1.08" stroke-linecap="butt"></path><path d="M13.88 12 L14.65 12" stroke="#BAB2AC" stroke-width="1.05" stroke-linecap="butt"></path><circle cx="16.30" cy="12.00" r="0.53" fill="#B9B2AC"></circle><circle cx="17.15" cy="9.95" r="0.53" fill="#B9B2AC"></circle><circle cx="19.20" cy="9.10" r="0.53" fill="#B9B2AC"></circle><circle cx="21.25" cy="9.95" r="0.53" fill="#B9B2AC"></circle><circle cx="22.10" cy="12.00" r="0.53" fill="#B9B2AC"></circle><circle cx="21.25" cy="14.05" r="0.53" fill="#B9B2AC"></circle><circle cx="19.20" cy="14.90" r="0.53" fill="#B9B2AC"></circle><circle cx="17.15" cy="14.05" r="0.53" fill="#B9B2AC"></circle></svg>
```

**flags/didnt-happen-light.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="didnt-happen"><circle cx="3" cy="12" r="1.9" fill="#B8315F"></circle><path d="M3 12 L7.4 12" fill="none" stroke="#B8315F" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" ></path><path d="M7.40 12 L8.17 12" stroke="#B83260" stroke-width="1.50" stroke-linecap="butt"></path><path d="M8.12 12 L8.89 12" stroke="#B83964" stroke-width="1.47" stroke-linecap="butt"></path><path d="M8.84 12 L9.61 12" stroke="#B8456B" stroke-width="1.43" stroke-linecap="butt"></path><path d="M9.56 12 L10.33 12" stroke="#B85575" stroke-width="1.37" stroke-linecap="butt"></path><path d="M10.28 12 L11.05 12" stroke="#B86880" stroke-width="1.31" stroke-linecap="butt"></path><path d="M11.00 12 L11.77 12" stroke="#B97B8B" stroke-width="1.24" stroke-linecap="butt"></path><path d="M11.72 12 L12.49 12" stroke="#B98E96" stroke-width="1.18" stroke-linecap="butt"></path><path d="M12.44 12 L13.21 12" stroke="#B99EA0" stroke-width="1.12" stroke-linecap="butt"></path><path d="M13.16 12 L13.93 12" stroke="#B9AAA7" stroke-width="1.08" stroke-linecap="butt"></path><path d="M13.88 12 L14.65 12" stroke="#B9B1AB" stroke-width="1.05" stroke-linecap="butt"></path><circle cx="16.30" cy="12.00" r="0.53" fill="#B9B2AC"></circle><circle cx="17.15" cy="9.95" r="0.53" fill="#B9B2AC"></circle><circle cx="19.20" cy="9.10" r="0.53" fill="#B9B2AC"></circle><circle cx="21.25" cy="9.95" r="0.53" fill="#B9B2AC"></circle><circle cx="22.10" cy="12.00" r="0.53" fill="#B9B2AC"></circle><circle cx="21.25" cy="14.05" r="0.53" fill="#B9B2AC"></circle><circle cx="19.20" cy="14.90" r="0.53" fill="#B9B2AC"></circle><circle cx="17.15" cy="14.05" r="0.53" fill="#B9B2AC"></circle></svg>
```

**flags/no-source-dark.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="no-source"><circle cx="8.30" cy="12.00" r="0.57" fill="#FFB3C8"></circle><circle cx="7.33" cy="14.33" r="0.57" fill="#FFB3C8"></circle><circle cx="5.00" cy="15.30" r="0.57" fill="#FFB3C8"></circle><circle cx="2.67" cy="14.33" r="0.57" fill="#FFB3C8"></circle><circle cx="1.70" cy="12.00" r="0.57" fill="#FFB3C8"></circle><circle cx="2.67" cy="9.67" r="0.57" fill="#FFB3C8"></circle><circle cx="5.00" cy="8.70" r="0.57" fill="#FFB3C8"></circle><circle cx="7.33" cy="9.67" r="0.57" fill="#FFB3C8"></circle><path d="M10.891 12 L10.892 12" stroke="#FFB3C8" stroke-width="1.15" stroke-linecap="round"></path><path d="M13.483 12 L14.784 12" stroke="#FFB3C8" stroke-width="1.15" stroke-linecap="round"></path><path d="M16.80 12 L21 12" fill="none" stroke="#FFB3C8" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" ></path><circle cx="21.2" cy="12" r="1.9" fill="#FFB3C8"></circle></svg>
```

**flags/no-source-light.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="no-source"><circle cx="8.30" cy="12.00" r="0.57" fill="#B8315F"></circle><circle cx="7.33" cy="14.33" r="0.57" fill="#B8315F"></circle><circle cx="5.00" cy="15.30" r="0.57" fill="#B8315F"></circle><circle cx="2.67" cy="14.33" r="0.57" fill="#B8315F"></circle><circle cx="1.70" cy="12.00" r="0.57" fill="#B8315F"></circle><circle cx="2.67" cy="9.67" r="0.57" fill="#B8315F"></circle><circle cx="5.00" cy="8.70" r="0.57" fill="#B8315F"></circle><circle cx="7.33" cy="9.67" r="0.57" fill="#B8315F"></circle><path d="M10.891 12 L10.892 12" stroke="#B8315F" stroke-width="1.15" stroke-linecap="round"></path><path d="M13.483 12 L14.784 12" stroke="#B8315F" stroke-width="1.15" stroke-linecap="round"></path><path d="M16.80 12 L21 12" fill="none" stroke="#B8315F" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" ></path><circle cx="21.2" cy="12" r="1.9" fill="#B8315F"></circle></svg>
```

**flags/not-cleared-tag-dark.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Not cleared"><circle cx="12" cy="12" r="6.5" fill="none" stroke="#FFB3C8" stroke-width="1.6"></circle><path d="M7.4 16.6 L16.6 7.4" stroke="#FFB3C8" stroke-width="1.6" stroke-linecap="round"></path></svg>
```

**flags/not-cleared-tag-light.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Not cleared"><circle cx="12" cy="12" r="6.5" fill="none" stroke="#B8315F" stroke-width="1.6"></circle><path d="M7.4 16.6 L16.6 7.4" stroke="#B8315F" stroke-width="1.6" stroke-linecap="round"></path></svg>
```

**icons/agent.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Agent"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><rect x="6.8" y="9.2" width="10.4" height="8.4" rx="3.2" fill="none" stroke="#1E1D24" stroke-width="1.10"></rect><circle cx="10.2" cy="13.4" r="1.05" fill="#1E1D24"></circle><circle cx="13.8" cy="13.4" r="1.05" fill="#1E1D24"></circle><path d="M12 9.2 L12 7.2" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="12" cy="6.3" r="1.4" fill="#F2789A"></circle></g></svg>
```

**icons/alerts.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Alerts"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M8 15.2 L8 11.4 C8 6.2 16 6.2 16 11.4 L16 15.2 L17.2 16.2 L6.8 16.2 Z" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M10.6 18.2 C11.1 19 12.9 19 13.4 18.2" fill="none" stroke="#1E1D24" stroke-width="0.9900000000000001" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="16.2" cy="7.2" r="1.7" fill="#F2789A"></circle></g></svg>
```

**icons/export.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Export"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M11.5 14 C11.5 11 13.5 9 16.5 7.5" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M13.8 7 L16.8 7.3 L16.6 10.2" fill="none" stroke="#1E1D24" stroke-width="0.9900000000000001" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="11.4" cy="14.6" r="1.8250000000000002" fill="#1E1D24"></circle></g></svg>
```

**icons/inbox.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Inbox"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M6.5 13 L6.5 16.4 Q6.5 17.6 7.7 17.6 L16.3 17.6 Q17.5 17.6 17.5 16.4 L17.5 13" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M6.5 13 L9.6 13 Q10.4 15 12 15 Q13.6 15 14.4 13 L17.5 13" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M12 5.8 L12 11" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M9.9 9 L12 11.1 L14.1 9" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**icons/log.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Log"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><circle cx="7.5" cy="8" r="1.425" fill="#1E1D24"></circle><path d="M10 8 L17 8" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="7.5" cy="12" r="1.425" fill="#F2789A"></circle><path d="M10 12 L17 12" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="7.5" cy="16" r="1.425" fill="#1E1D24"></circle><path d="M10 16 L15 16" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**icons/map.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Map"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M8 9 L8 15" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M16 11 C16 14.5 8.5 12.5 8 15" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="8" cy="7.2" r="1.9" fill="#FFFFFF" stroke="#1E1D24" stroke-width="1.10"></circle><circle cx="8" cy="16.8" r="1.9" fill="#FFFFFF" stroke="#1E1D24" stroke-width="1.10"></circle><circle cx="16" cy="9.2" r="2.1" fill="#F2789A"></circle></g></svg>
```

**icons/memory.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Memory"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><ellipse cx="12" cy="8" rx="5" ry="2" fill="none" stroke="#1E1D24" stroke-width="1.10"></ellipse><path d="M7 8 L7 16 C7 17.8 17 17.8 17 16 L17 8" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M7 12 C7 13.8 17 13.8 17 12" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**icons/rules.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Rules"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><rect x="7" y="5.5" width="10" height="13" rx="2.6" fill="none" stroke="#1E1D24" stroke-width="1.10"></rect><path d="M9.6 12.2 L11.4 14 L14.6 10.3" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**icons/stop.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Stop"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><circle cx="12" cy="12" r="6.2" fill="none" stroke="#1E1D24" stroke-width="1.10"></circle><rect x="9.8" y="9.8" width="4.4" height="4.4" rx="1.2" fill="#1E1D24"></rect></g></svg>
```

**icons/tick.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="This was fine"><g transform="translate(12 12) scale(1.25) translate(-12 -12)"><circle cx="12" cy="12" r="7" fill="none" stroke="#1E1D24" stroke-width="1.1"></circle><path d="M9 12.2 L11.1 14.3 L15.1 9.8" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**icons/walk-back.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Walk back"><g transform="translate(12 12) scale(1.3) translate(-12 -12)"><path d="M7.3 9.6 A5.6 5.6 0 1 1 6.5 13" fill="none" stroke="#1E1D24" stroke-width="1.1" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M5.9 6.9 L7.2 9.8 L10.1 8.9" fill="none" stroke="#1E1D24" stroke-width="0.9900000000000001" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><path d="M12 9.2 L12 12.2 L14 13.4" fill="none" stroke="#1E1D24" stroke-width="0.9900000000000001" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**icons/zoom.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Zoom"><circle cx="10.5" cy="10.5" r="7.2" fill="none" stroke="#1E1D24" stroke-width="1.1"></circle><path d="M15.8 15.8 L20.5 20.5" fill="none" stroke="#1E1D24" stroke-width="1.4850000000000003" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><g transform="translate(10.5 10.5) scale(1.0) translate(-10.5 -10.5)"><path d="M8 13.5 C9 10 11 10.5 12.5 9" fill="none" stroke="#1E1D24" stroke-width="0.9900000000000001" stroke-opacity="1" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="13.2" cy="8.6" r="1.425" fill="#F2789A"></circle></g></svg>
```

**verdicts/broke-a-rule.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Broke a rule"><path d="M1.00 12.00 L1.59 12.00" stroke="#f5ca66" stroke-width="2.76" stroke-linecap="round" stroke-opacity="1"></path><path d="M1.59 12.00 L2.05 12.00" stroke="#f5c05f" stroke-width="2.68" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.05 12.00 L2.42 12.00" stroke="#f6b658" stroke-width="2.60" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.42 12.00 L2.72 12.00" stroke="#f6ac51" stroke-width="2.52" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.72 12.00 L3.00 12.00" stroke="#f7a24b" stroke-width="2.44" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.00 12.00 L3.28 12.00" stroke="#f69a59" stroke-width="2.36" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.28 12.00 L3.58 12.00" stroke="#f59267" stroke-width="2.28" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.58 12.00 L3.95 12.00" stroke="#f48b76" stroke-width="2.20" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.95 12.00 L4.41 12.00" stroke="#f38384" stroke-width="2.12" stroke-linecap="round" stroke-opacity="1"></path><path d="M4.41 12.00 L5.00 12.00" stroke="#f27b92" stroke-width="2.04" stroke-linecap="round" stroke-opacity="1"></path><g transform="translate(5.5 0) scale(0.78)"><circle cx="12" cy="12" r="7" fill="none" stroke="#B8315F" stroke-width="1.5"></circle><path d="M9.4 9.4 L14.6 14.6 M14.6 9.4 L9.4 14.6" fill="none" stroke="#B8315F" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**verdicts/clear.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Clear"><path d="M1.00 12.00 L1.59 12.00" stroke="#8F8A8C" stroke-width="2.36" stroke-linecap="round" stroke-opacity="1"></path><path d="M1.59 12.00 L2.05 12.00" stroke="#8F8A8C" stroke-width="2.28" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.05 12.00 L2.42 12.00" stroke="#8F8A8C" stroke-width="2.20" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.42 12.00 L2.72 12.00" stroke="#8F8A8C" stroke-width="2.12" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.72 12.00 L3.00 12.00" stroke="#8F8A8C" stroke-width="2.04" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.00 12.00 L3.28 12.00" stroke="#8F8A8C" stroke-width="1.96" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.28 12.00 L3.58 12.00" stroke="#8F8A8C" stroke-width="1.88" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.58 12.00 L3.95 12.00" stroke="#8F8A8C" stroke-width="1.80" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.95 12.00 L4.41 12.00" stroke="#8F8A8C" stroke-width="1.72" stroke-linecap="round" stroke-opacity="1"></path><path d="M4.41 12.00 L5.00 12.00" stroke="#8F8A8C" stroke-width="1.64" stroke-linecap="round" stroke-opacity="1"></path><g transform="translate(5.5 0) scale(0.78)"><circle cx="12" cy="12" r="7" fill="none" stroke="#1E1D24" stroke-width="1.5"></circle><path d="M9 12.2 L11.1 14.3 L15.1 9.8" fill="none" stroke="#1E1D24" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path></g></svg>
```

**verdicts/needs-a-look.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Needs a look"><path d="M1.00 12.00 L1.59 12.00" stroke="#f5cc68" stroke-width="2.56" stroke-linecap="round" stroke-opacity="1"></path><path d="M1.59 12.00 L2.05 12.00" stroke="#f5c865" stroke-width="2.48" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.05 12.00 L2.42 12.00" stroke="#f5c362" stroke-width="2.40" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.42 12.00 L2.72 12.00" stroke="#f5bf5f" stroke-width="2.32" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.72 12.00 L3.00 12.00" stroke="#f5ba5c" stroke-width="2.24" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.00 12.00 L3.28 12.00" stroke="#f6b658" stroke-width="2.16" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.28 12.00 L3.58 12.00" stroke="#f6b155" stroke-width="2.08" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.58 12.00 L3.95 12.00" stroke="#f6ad52" stroke-width="2.00" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.95 12.00 L4.41 12.00" stroke="#f6a84f" stroke-width="1.92" stroke-linecap="round" stroke-opacity="1"></path><path d="M4.41 12.00 L5.00 12.00" stroke="#f6a44c" stroke-width="1.84" stroke-linecap="round" stroke-opacity="1"></path><g transform="translate(5.5 0.4) scale(0.78)"><path d="M12 5.2 C12.6 5.2 13 5.5 13.3 6 L19.2 16.4 C19.8 17.4 19.1 18.6 17.9 18.6 L6.1 18.6 C4.9 18.6 4.2 17.4 4.8 16.4 L10.7 6 C11 5.5 11.4 5.2 12 5.2 Z" fill="none" stroke="#9A5200" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path><path d="M12 10 L12 13.4" fill="none" stroke="#9A5200" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="12" cy="15.9" r="0.95" fill="#9A5200"></circle></g></svg>
```

**verdicts/not-checked.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Not checked"><path d="M1 12 L5 12" stroke="#6B6975" stroke-width="1.6" stroke-dasharray="0.1 2.6" stroke-linecap="round"></path><g transform="translate(5.5 0) scale(0.78)"><circle cx="12" cy="12" r="7" fill="none" stroke="#6B6975" stroke-width="1.6" stroke-dasharray="0.1 3" stroke-linecap="round"></circle></g></svg>
```

**verdicts/stopped.svg**
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" role="img" aria-label="Stopped"><path d="M1.00 12.00 L1.59 12.00" stroke="#5E5A60" stroke-width="2.36" stroke-linecap="round" stroke-opacity="1"></path><path d="M1.59 12.00 L2.05 12.00" stroke="#5E5A60" stroke-width="2.28" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.05 12.00 L2.42 12.00" stroke="#5E5A60" stroke-width="2.20" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.42 12.00 L2.72 12.00" stroke="#5E5A60" stroke-width="2.12" stroke-linecap="round" stroke-opacity="1"></path><path d="M2.72 12.00 L3.00 12.00" stroke="#5E5A60" stroke-width="2.04" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.00 12.00 L3.28 12.00" stroke="#5E5A60" stroke-width="1.96" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.28 12.00 L3.58 12.00" stroke="#5E5A60" stroke-width="1.88" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.58 12.00 L3.95 12.00" stroke="#5E5A60" stroke-width="1.80" stroke-linecap="round" stroke-opacity="1"></path><path d="M3.95 12.00 L4.41 12.00" stroke="#5E5A60" stroke-width="1.72" stroke-linecap="round" stroke-opacity="1"></path><path d="M4.41 12.00 L5.00 12.00" stroke="#5E5A60" stroke-width="1.64" stroke-linecap="round" stroke-opacity="1"></path><g transform="translate(5.5 0) scale(0.78)"><circle cx="12" cy="12" r="7" fill="none" stroke="#1E1D24" stroke-width="1.5"></circle><rect x="9.9" y="9.9" width="4.2" height="4.2" rx="1.1" fill="#1E1D24"></rect></g></svg>
```



---

## Appendix B. Branch generator

```ts
// Recursive tapered tree. Returns SVG elements as strings. Use a seeded PRNG (mulberry32) for repeatable output.
function mulberry32(a: number) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const RAMP = [[242,120,154],[247,162,75],[245,207,106]]; // coral -> tangerine -> butter, root to tip
function mix(t: number) { t = Math.max(0, Math.min(1, t)); const [a, b, k] = t < 0.55 ? [RAMP[0], RAMP[1], t / 0.55] : [RAMP[1], RAMP[2], (t - 0.55) / 0.45]; return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join(',')})`; }
export function tree(x: number, y: number, ang: number, len: number, width: number, depth: number, maxDepth: number, rnd: () => number, out: string[], spread = 0.45, shrink = 0.76) {
  if (depth > maxDepth || len < 3) return;
  const bend = (rnd() * 0.7) - 0.35;
  const x2 = x + Math.cos(ang) * len, y2 = y + Math.sin(ang) * len;
  const c1 = [x + Math.cos(ang + bend) * len * 0.45, y + Math.sin(ang + bend) * len * 0.45];
  const c2 = [x2 - Math.cos(ang - bend) * len * 0.35, y2 - Math.sin(ang - bend) * len * 0.35];
  const col = mix(depth / maxDepth);
  out.push(`<path d="M${x.toFixed(1)} ${y.toFixed(1)} C${c1[0].toFixed(1)} ${c1[1].toFixed(1)} ${c2[0].toFixed(1)} ${c2[1].toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}" fill="none" stroke="${col}" stroke-width="${Math.max(0.6, width).toFixed(2)}" stroke-linecap="round"/>`);
  const k = rnd() < 0.7 ? 2 : 3;
  for (let i = 0; i < k; i++) {
    const a = ang + spread * (i - (k - 1) / 2) * (0.7 + rnd() * 0.5);
    tree(x2, y2, a, len * shrink * (0.85 + rnd() * 0.25), width * 0.68, depth + 1, maxDepth, rnd, out, spread, shrink);
  }
  if (depth === maxDepth) out.push(`<circle cx="${x2.toFixed(1)}" cy="${y2.toFixed(1)}" r="1.6" fill="${col}"/>`);
}
// Hero: tree(1240, 470, -Math.PI/2 - 0.12, 110, 9, 0, 7, mulberry32(21), out, 0.45, 0.76) on a 1472 x 470 canvas.
```
