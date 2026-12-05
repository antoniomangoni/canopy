# Canopy design system · v2.2

v2.0 written 5 Dec 2026 by the designer (Jacklyn) with Claude. v2.1 updated the same day by the designer with Lovable, after building the key screens as a working app. v2.2 updated the same day, after the designer reviewed the Today, Week and Log screens. Where versions differ, the newest wins (v2.2, then v2.1, then v2.0). Built to be read by another agent (Lovable or Claude) that will build and expand the Canopy screens. Everything here is decided unless it is under a heading that says **Proposed** or **Open**.

---

## What changed in v2.2

Read this first if you know v2.1. All of it is **Decided** by the designer.

| # | Change | Section |
|---|---|---|
| 1 | **Dashboard on Today and Week.** Both screens open with the same dashboard card: three number cards (Flagged, Resolved, Needs you), a line chart, and a table that stays closed until asked for. It replaces the one-line summary strip and the grey day cards | 9.7, 12.1, 12.7 |
| 2 | **Number cards.** Label top left, the icon in a circle in the **top right corner**, the number below | 9.7 |
| 3 | **Section titles.** Every section of every screen has a large title with its Canopy icon. Small uppercase labels are only for labels inside a panel | 9.11 |
| 4 | **Closed until asked for.** The day table (Week) and the time table (Today) sit behind a "Show" row | 9.12 |
| 5 | **One card for the map and what goes with it.** Today: the café map with **Needs you** in a side column. Week: the week map with **Recurring issues** in a side column. Same card, same widths, same divider | 12.1, 12.7 |
| 6 | **Recurring issues.** An issue that happens more than once in the week is called out: a button per issue on the same line as the title, one card at a time, a week line marking each day it happened, and ×N on the map box | 9.10, 12.7 |
| 7 | **"Resolved".** The word for a flag the owner has dealt with is "resolved"; the action is "Resolve". Never "ticked as fine" or "This was fine" | 13, 9.1, 11.2 |
| 8 | **Log: rules breached first.** The Log opens with a panel listing each rule that was breached and the events to review, before any filtering | 12.4 |
| 9 | **Log: trace in the side panel.** "Open in trace" unfolds the trace inside the event panel; the page is never left | 12.4 |
| 10 | **Whole-week record.** The Log shows the whole week or any single day; earlier days can be opened | 12.4, 12.7 |
| 11 | **Tried and rejected:** grey day cards with volume bars, stacked recurring cards, loose "Needs you" cards beside the map, small uppercase section labels | 16 |

---

## What changed in v2.1

Read this if you know v2.0. Each line points at the section that holds the detail. All of it is **Decided** by the designer unless marked otherwise.

| # | Change | Section |
|---|---|---|
| 1 | **Depth.** "Almost no shadows" is replaced by a three-step, warm-tinted elevation scale, a recessed trace canvas, a flag halo and a pulse glow | 6.4, 14.1 |
| 2 | **Page wash.** The page is mostly cream, with a faint cool tint at the top that warms to peach as the page scrolls. The header and cards stay flat white | 4.5 |
| 3 | **Header.** White, with a border and a resting shadow, so it stands off the page. Nav is now Today · Week · Flags · Log | 9.9, 12 |
| 4 | **Trace canvas.** Plain off-white, slightly recessed. No texture | 10.7 |
| 5 | **Zoomable trace.** One map with three levels: the whole café, one branch, the flag | 10.4 |
| 6 | **Opens in place.** A flag's detail opens from its own box, on the map and in the Flags inbox. Never a second card | 9.4, 10.8, 12.3 |
| 7 | **Path animation.** Opening a flag is a slow reveal along its path: one glide, the line drawing branch by branch with a travelling pulse, boxes fading up, then the box opening | 10.9 |
| 8 | **Didn't happen.** The focus is the thing that is missing: a dashed "Not delivered" box, which replaces the ghost circle. The commitment box loses its corner circle | 10.3, 10.5 |
| 9 | **Week screen.** New owner screen: the same map with the week's counts, each box opening day by day | 12.7 |
| 10 | **Owner / Auditor switch** in the avatar menu | 12 |
| 11 | **Tried and rejected**, so nobody proposes them again: the dot grid, a Cartesian grid, growth-ring lines, a strong full-page gradient | 16 |

Unchanged from v2.0 in v2.1: sections 1, 2, 3, 5, 7, 8, 13 and both appendices. (v2.2 then changed the wording rules in 13.)

---

## 0. How to use this file

1. Read sections 1 and 2 first. They say what Canopy is and what to protect.
2. Copy `tokens.css` (section 14 and the zip) into the project and use the tokens, not raw hex values. Never invent a colour, a font size, a spacing value or a shadow that is not in this file.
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
6. **Calm actions.** Two quiet actions on a flag: see the trace, or mark it as resolved. No alarms, no red banners, no modals that block.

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
| What should have happened | `--ghost` grey, dotted or dashed | Decorative ghost shapes. The missing step of a "Didn't happen" flag is not a ghost: it is the flagged box (10.5) |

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
- Ghost shapes are decorative. Anything that stands for a missing step needs real words ("Not delivered", "nothing recorded by 9:00") so the meaning is never colour or shape alone.
- Information is never carried by colour alone: every status has a glyph and a word.

### 4.4 Dark mode
**Decided for the logo, the flags and the confidential tag. Proposed for all surfaces.** Tokens are in `tokens.css` under `[data-theme="dark"]`. Surfaces step up in lightness: `--bg` `#17161C`, `--surface` `#1E1D24`, `--surface-inset` `#2A2930`, `--line` `#3A3942`. Text is `#F3EEE8`, muted `#A9A5B0`. Flags use `#FFB3C8` on `#3A2530`, confidential uses `#C3B8FF` on `#2C2846`. The warm ramp keeps its three raw values in both themes. Values marked "proposed" in `tokens.css` have not been checked by the designer.

### 4.5 Page wash (new in v2.1)
**Decided.** The page is **predominantly cream**. The cool blue and warm peach of the brand banner appear only as a faint tint that shifts as the page scrolls.

| Token | Value | Use |
|---|---|---|
| `--sky` | `#DFE9F5` | The cool tint, top left of the page only |
| `--peach` | `#FBE2D0` | Where the page ends up after about two screens of scrolling |
| `--page-wash` | see below | The only place these two colours are used |

```css
--page-wash:
  radial-gradient(120vw 70vh at 0% 0%, rgb(223 233 245 / 0.75), transparent 70%),
  linear-gradient(180deg, var(--cream) 0, var(--cream) 55vh, #FCF1E7 130vh, var(--peach) 230vh);

body { background-color: var(--bg); background-image: var(--page-wash); background-repeat: no-repeat; min-height: 100dvh; }
```
- The wash is sized in viewport heights and **scrolls with the page** (never `background-attachment: fixed`). That is what makes the colour shift while scrolling: the first screen is cream with a breath of blue, and the page warms as you go down.
- The wash sits **only behind the page**. Surfaces (header, cards, nodes, menus) are flat `--surface` white. No gradient on any surface, no glass.
- `--sky` and `--peach` are atmosphere, not meaning. Never use them for text, borders, chips or states. Colour in the interface still only means "look here".
- **Contrast on the wash (measured).** `--text-2` body copy is 7.7 on full `--peach`: fine everywhere. `--text-muted` is 5.1 on cream and 4.8 on the mid tone `#FCF1E7`, but **4.3 on full `--peach` and 4.4 on full `--sky`, which is below AA for small text**. Full peach is only reached about two screens down, and the sky tint is laid over cream at 75%, so most pages never get there. Rule: small muted text that sits directly on the page (not on a card) more than two screens down uses `--text-2`. This has not been audited screen by screen yet; see section 16.
- Dark mode: no wash. Use flat `--bg`. (**Open**, with the rest of dark mode.)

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

### 6.4 Borders, elevation, motion (amended in v2.1)
**Decided.** v2.0 said "almost no shadows". The designer found the result flat and unrealistic, so that rule is replaced by a restrained, warm-tinted scale with exactly three steps. Borders still carry structure; shadows only add depth on top of them.

| Step | Token | Used on |
|---|---|---|
| 1 · Resting | `--elev-1` | Cards, trace nodes, the header at rest, chips that act as buttons |
| 2 · Raised | `--elev-2` | Hovered or selected cards and nodes, the header once the page has scrolled, the open flag card |
| 3 · Floating | `--elev-3` | Menus, tooltips, toasts, the log drawer, the controls that float on the trace canvas |
| Recessed | `--well` | The trace canvas, inset panels ("Why this was flagged"), the selected state of a toggle |
| Pressed | `--press` | Primary button while pressed |
| Flag halo | `--halo-flag` | The flagged box of a flag, and nothing else |
| Pulse | `--pulse` | The dot that travels a flag's path (10.9), and nothing else |

```css
--elev-1: inset 0 1px 0 rgb(255 255 255 / 0.9), 0 1px 2px rgb(30 29 36 / 0.05), 0 3px 8px -3px rgb(84 54 24 / 0.08);
--elev-2: inset 0 1px 0 rgb(255 255 255 / 0.9), 0 2px 4px rgb(30 29 36 / 0.05), 0 12px 28px -10px rgb(84 54 24 / 0.18);
--elev-3: inset 0 1px 0 rgb(255 255 255 / 0.9), 0 4px 10px rgb(30 29 36 / 0.06), 0 28px 56px -16px rgb(84 54 24 / 0.28);
--well:   inset 0 2px 6px rgb(84 54 24 / 0.07), inset 0 0 0 1px var(--line);
--press:  inset 0 2px 4px rgb(30 29 36 / 0.18);
--halo-flag: 0 0 0 4px rgb(242 120 154 / 0.14), 0 6px 18px -6px rgb(184 49 95 / 0.28);
--pulse:  0 0 0 3px rgb(242 120 154 / 0.22), 0 0 14px 2px rgb(247 162 75 / 0.6);
```

**Rules.**
- Use only these tokens. Never write a one-off `box-shadow`. If a new surface needs depth, give it one of the three steps.
- Shadows are tinted with ink and warm brown, never neutral grey or black. Every raised surface has the 1px light top edge that is built into the tokens.
- Borders stay: 1px `--line` on cards, 1px `--line-strong` on trace nodes and the header.
- Still forbidden: glass and blur, gradients on surfaces, glows on anything that is not a flag path, colour that does not mean "look here".
- A hot path has a soft warm glow under its stroke (the same path, blurred 5px, at 45% opacity). Nothing else glows.

**Motion. Decided.**
| What | Timing |
|---|---|
| Hover and focus (shadow, lift of 1px, colour) | 150ms ease-out |
| Panels, selection, dimming on the map | 200ms ease-out |
| Things appearing (branch rows, a card's content) | 240ms ease-out, rising 6px |
| A flag card or flag box opening in place | 300ms (inbox) / 500ms (map) ease, height only |
| Camera moves on the map (open a branch, zoom buttons) | 420ms / 200ms |
| Opening a flag on the map | The slow reveal, about 3 to 4.5 seconds. See 10.9 |

- Motion is calm, slow and continuous. Nothing bounces, pops, scales up or overshoots.
- `prefers-reduced-motion`: every animation and transition is switched off, and the end state is shown at once.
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
| `tick.svg` | Resolve / resolved | Secondary icon button on a flag |

### 7.3 Verdict glyphs (files in `assets/verdicts`)
Five states, two colours. Each is a short grey or warm line leading into a glyph.
| File | State | Meaning |
|---|---|---|
| `clear.svg` | Clear | Recorded, sourced, no rule matched. Most of the map |
| `needs-a-look.svg` | Needs a look | An LLM-judged finding. Tangerine triangle |
| `broke-a-rule.svg` | Rule broken | A rule matched. Coral circle and cross |
| `not-checked.svg` | Not checked | Recorded, no rule covers it yet. Dotted circle |
| `stopped.svg` | Stopped | Real-time guardrail. **Vision only**, fade it and keep it out of the demo |

The tick used for "resolved" is the circle-with-check from `clear.svg`, on its own: `icons/tick.svg`.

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
| **Resolve** | Secondary icon button with the tick glyph, label "Resolve" (v2.2: was "This was fine") |
| **See the trace** | Primary with the `zoom` icon and the label "See the trace" |
| States (**Decided** in v2.1) | **Primary.** Rest: `--elev-1`. Hover: background `--ink-hover` `#2C2B33` and `--elev-2`. Pressed: moves down 1px, `--press`. **Secondary.** Hover: `--surface` fill and `--elev-1`. Pressed: moves down 1px, `--surface-inset` fill. **Secondary icon button.** `--surface` fill, 1px `--line-strong`, `--elev-1`; hover `--elev-2`. **Selected** (for example "See the trace" on the trace screen): `--surface-inset` fill with `--well`. **Quiet** (text only, for "Reopen"): hover `--surface-inset`. Focus: ring in 6.4. Disabled: 40% opacity, no hover |

### 9.2 Chips and tags
- **Flag chip.** Height 28, pill, padding 0 12 0 8, 13/16 weight 600, glyph 18 + label. Light: `--flag` text on `--flag-bg`, 1px `--flag-border`. Dark: `#FFB3C8` on `#3A2530`, 1px `#7A3550`. Labels: "No source", "Didn't happen", "Confidential broken".
- **Confidential chip.** Same shape. `--conf` text on `--conf-bg`, 1px `--conf-border`, the document-and-seal glyph, label "Confidential". On a flag card it sits **right next to the flag chip**.
- **Judged tag.** Small pill, mono 10, `--look` text on `--look-bg`, 1px `--look` border, label "judged".
- **Order id tag.** Small pill, white, 1px `--line`, mono 10 muted.
- **Not cleared tag.** Small pill, `--flag` on `--flag-bg`, a circle-with-slash glyph, label "not cleared for this".
- **Clearance label.** Mono 10 muted: "cleared for: open".

### 9.3 Cards
White surface, 1px `--line`, radius 20, padding 24, `--elev-1`. Inset panels inside a card: `--surface-inset`, radius 16, padding 16–20, `--well`.

**States (Decided in v2.1).** A card that can be clicked lifts 1px and goes to `--elev-2` on hover. A selected or open card has a 1px `--ink` border and `--elev-2`. A flag card whose path is showing on the map has a `--flag-border` border and `--elev-2`.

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

**Opens in place (Decided in v2.1).** Wherever a flag is shown in short form (a row in the Flags inbox, a box on the map), clicking it **opens that same box** to show the rest. It never opens a second card beside or below it.
- Closed: chips and meta on one line, title under them, a chevron on the right.
- Open: the same box grows downward (height only, 300ms). Border becomes 1px `--ink`, shadow `--elev-2`, the chevron turns 90°. Inside, under a `--divider` hairline: the body, "Why this was flagged" in an inset panel, the two actions, and the mini trace of the path.
- Clicking the header again closes it. Only one is open at a time. The address carries the open flag's id.
- Closed content is not reachable by keyboard or screen reader (`inert`); the header has `aria-expanded`.

### 9.5 Trace node
Height **56** (earlier boards used 54), radius 12, padding 0 16, `--elev-1`. Hover: lifts 1px, `--elev-2`. The node whose branch is open has a 2px `--ink` ring and `--elev-2`. Two lines: a mono sub-line 11/16 in `--text-muted` (what kind of thing it is, e.g. "finance · pay") over a label 14/20 weight 600 in `--ink` (what it was). See section 10 for the states.

### 9.6 Log row
Grid: `# · time · by · kind · rule · glyph`. Mono 12/16. Padding 8 16. A flagged row has `--flag-bg` and the rule name in `--flag`. Footer: "chain intact · 1,204 events · append only" with the clear glyph.

### 9.7 Dashboard card (replaces the summary strip in v2.2)
**Decided.** The first card on Today and on Week. One component, fed hours on Today and days on Week, so the two never differ in look or meaning. White card, radius 16, padding 20, 20 between its parts.
1. **Title row.** The screen title (24/32 weight 600: "Today at the café", "This week at the café") with the date or date range right-aligned in mono 12 muted. Today also says how fresh the data is ("updated 2 min ago").
2. **Three number cards** in one row, 12 apart: **Flagged** (`alerts` icon), **Resolved** (`tick` icon), **Needs you** (`inbox` icon).
   - Radius 12, 1px `--line`, white, padding 12 16.
   - **Top row:** the label top left (14/20 weight 600, `--text-2`), the icon top right in a 32px white circle with a 1px `--line` border (glyph 20). **Below:** the number in mono, 32/40 weight 600, `--ink`.
   - **Needs you** above zero is the only coloured card: `--flag-bg` fill, `--flag-border` border, label and number in `--flag`. At zero it looks like the other two.
3. **Line chart**, 192 high. Two lines in the trace's own strokes over the days (Week) or the hours (Today):
   - **Flagged:** solid 2.4px, the warm gradient butter → tangerine → coral, left to right.
   - **Resolved:** the dotted grey trace line (1.8px, round dots, `--edge`).
   - The gap between them is filled `--flag-bg`: that area is what still needs the owner. Under the resolved line, `--surface-inset`.
   - Soft S-curves between points; a curve never overshoots a value. One dashed guide at the maximum and a solid baseline, each with its value in mono 11.
   - Points: an open day or hour is a 16px `--flag` dot with the flag halo; a fully resolved one is a 24px white circle with the tick; a clear one a small grey dot; one that has not happened a hollow dot. The count sits above the point in mono.
   - Labels under each column in mono 11 ("Mon", "Today"; "08:00"). On Week each column is a link to that day.
4. **A closed table** (9.12): "Day by day" on Week, "Each flag, by time" on Today.

Nothing else goes in this card. Action counts, volume bars and per-day glyphs were tried and removed as overwhelming.

### 9.8 Tabs, inputs, tables, toasts
**Proposed, not yet designed.** Derive them from the rules above:
- Tabs: text 14/20 weight 600, an ink underline 2px on the active tab, no filled backgrounds.
- Inputs: height 40, radius 8, 1px `--line-strong`, white fill, 14/20; focus ring per 6.4; error uses `--flag` border and a sentence below, never red text alone.
- Tables: no zebra stripes, 1px `--divider` between rows, row height 40 minimum, numbers in DM Mono.
- Toasts: bottom left, white card, 1px `--line`, ink text, one action. No colour except a leading glyph.

**Built in v2.1 as above, now Decided:** tabs (with a mono count after each label), the search input, the log table, toasts (`--elev-3`, radius 12, the action is an ink pill: "Undo").

### 9.9 Header (new in v2.1)
**Decided.** Height 64, sticky. **White `--surface`**, 1px `--line-strong` bottom border, `--elev-1` at rest and `--elev-2` once the page has scrolled more than 4px. The white bar on the tinted page is what gives the header its contrast; do not tint the header.
- Left: wordmark (height 44). Nav: **Today · Week · Flags · Log**, 14/20 weight 600 in `--text-muted`, hover `--ink`, active `--ink` with a 2px ink underline on the bottom edge of the header.
- **Flags** carries the count of open flags in a small pill: mono 11, `--flag` on `--flag-bg`, 1px `--flag-border`. It disappears at zero.
- Right: alerts icon button (the dot goes grey when nothing needs the owner), "Export for auditor" (secondary), then the account pill: 32px ink circle with initials plus the current view, "Owner" or "Auditor".
- The account menu (`--elev-3`) shows the business and date, then **View as**: "Owner · glance and act" / "Auditor · check the record". Choosing Auditor goes to the Log and shows the small mono details (rule ids, event numbers, hashes) on every screen.

### 9.10 Recurring issue card (new in v2.2; replaces the Day card)
**Decided.** The v2.1 Day card (date, grey volume bar, action count) is **removed**: the designer found it overwhelming.

A recurring issue is the same kind of flag from the same function, **two or more times** between Monday and today. It stays called out even when every occurrence has been resolved.

- **Card.** Radius 16, 1px `--flag-border`, white, padding 16, no shadow when it sits in a side column.
- **Head.** The flag glyph (32), what keeps happening in plain words (16/24 weight 600: "Ordering promised a delivery time and missed it"), under it the flag name and the function in caption ("Didn't happen · Ordering"). Right: a pill "×3 this week" in `--flag` on `--flag-bg`.
- **Week line.** One column per day, joined by the **dotted trace line** (the same stroke as 10.2). A day it did not happen is a small grey dot with the day in mono. A day it happened is a 28px circle: `--flag` fill with the flag halo while it needs the owner, white with the tick once resolved. Under it the day, the time, and "Needs you" (`--flag`, weight 600) or "Resolved" (muted). Each mark links to that event in the record.
- **Foot.** "3 times · 2 resolved · 1 needs you", and a secondary button **Show on the map** (`zoom` icon), which opens the flag on the map beside it.
- **Switching.** One card shows at a time. Each issue has a pill button: flag glyph in a white circle, name, ×N in mono, and a coral dot while any occurrence needs the owner. The chosen one is ink with white text. The choice is kept in the address.
- **On the map.** The box for a recurring issue carries a ×N badge.
- **None this week:** the `clear` glyph and "Nothing recurred this week."

### 9.11 Section title (new in v2.2)
**Decided.** Every section of a screen starts with the same title: 20/28 weight 600, `--ink`, with its Canopy icon (24) on the left and 8 between. Map: `map`. Needs you: `inbox`. Recurring issues: `alerts`. The record: `log`. Rules breached: `rules`. A count sits after the title as a small pill (mono 12, `--flag` on `--flag-bg`). A caption or a link may share the row, right-aligned.
The small uppercase label (11/16, tracked) is only for labels **inside** a panel (table heads, "Why this was flagged"). Never use it as a section heading: it was too faint.

### 9.12 Closed table (new in v2.2)
**Decided.** A table the reader opens only when they want it. Closed, it is one quiet row above a 1px `--divider`: the label on the left (14/20 weight 600), "Show" and a chevron on the right; hover `--surface-inset`. Open, the chevron turns and the label reads "Hide"; the table unfolds with the same motion as a flag opening in place (grid rows 0fr to 1fr, 300ms) and is `inert` while closed. Closed is the default on every load.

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
- **As built in v2.1:** columns start at x = 20, 290 and 540, with a fourth unlabelled column at 870 for what followed (the missing step, the recipient). Column widths 220, 170, 250, 230. The map is 1120 wide. Row pitch 68, node height 56, first row at y = 56.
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
| Commitment, nothing followed | A straight line 2.4px that fades from coral to `--ghost` grey, ending at the dashed "Not delivered" box (10.5). **Changed in v2.1:** no ghost circle |

### 10.3 Node states
| State | Border | Fill | Extra |
|---|---|---|---|
| Normal | 1px `--line-strong` | white | |
| Input | 1.2px `--ink` | cream | origin in sub-line |
| System (files, terminal, browser) | 1.2px `--ink` | cream | a ground line 8px above the bottom edge |
| Commitment | 1px `--line-strong` | white | **Changed in v2.1: no circle.** The sub-line says what it is: "note · commitment" |
| Needs a look | 2px `--tangerine-text` | white | triangle badge top right |
| Flagged | 2px `--flag` | `--flag-bg` | `--halo-flag`. The flag's own glyph in a 32px white badge at the top right (1px `--flag-border`, `--elev-2`) |
| Missing (new in v2.1) | 2px **dashed** `--flag` | `--flag-bg` | `--halo-flag` and the "Didn't happen" glyph badge. The step that should have happened and did not. Label "Not delivered", sub-line "nothing recorded by 9:00" |
| Confidential source | 1.4–2px `--conf` | `--conf-bg` | "Confidential" chip above |
| Ghost (what should have been) | none | none | **Removed in v2.1** for the "Didn't happen" flag; see Missing above |
| Stopped (vision) | 1px dashed `--ink` at 50% | white | |

### 10.4 Zoom and interaction (Decided in v2.1)
The trace is **one map with three levels**. The owner sees the large overview first, then zooms into the smaller branches and the flags. The same component is used on Today, Week, Trace detail and (small, without controls) in the Flags inbox, so zoom behaves the same everywhere.

```text
Level 1  Whole café          Level 2  One branch               Level 3  The flag
inputs → who → what          one doer or one group opened      one path, nothing else
grouped, with counts         single actions, times, ids        the flag pattern from 10.5
"57 invoices paid"           "08:41 · #412  Paid Beanco €312"  the flagged box opens (10.8)
warm paths visible           the rest fades to 22%             the rest is removed
```

| Action | Result |
|---|---|
| Hover a node (level 1) | Its connected nodes and edges stay full; everything else dims to 40% |
| Click an input or a doer | Level 2 for that doer: its inputs and actions stay, the rest fades to 22% |
| Click a grouped action ("412 orders taken") | Level 2 for that group: its five newest single actions appear in the fourth column as rows (44 high, 240 wide, pitch 52), then "+ 407 more · see them in the log". Each row opens that event in the log |
| Click a flagged box, a flag chip, a flag card or a "Jump to" button | Level 3 for that flag, with the slow reveal (10.9) |
| Scroll or pinch | Zooms between 25% and 260%. Zooming in past 1.6× the fitted size opens the branch nearest the middle of the view; zooming out below 1.08× returns to the whole café |
| Drag | Pans |
| Arrow keys | Move between connected nodes (left and right) and within a column (up and down). Enter opens. Esc steps back one level |
| Click a "judged" tag | Opens the events it rests on, in the log |

**Camera.** When the level changes, the camera glides (420ms) to frame what is in focus with 40px of padding, at no more than 115% for the whole map and 150% for a branch or a flag.

**Controls that float on the canvas** (all `--surface`, pill, `--elev-3`, 12px from the edges):
- Top left: a breadcrumb, "Whole café › Finance › 57 invoices paid". Earlier steps are buttons.
- Top right (Today and Week): "Jump to" with one glyph button per open flag.
- Bottom left: zoom out, zoom in, the zoom level in mono, and "Whole café" (or "Whole week"). When a flag is open: "Follow the path again", which replays 10.9. On the trace screen, after zooming out: "Back to the flag".
- Bottom right: a small overview map (148 wide) with a frame showing what is in view. It hides when the whole map is visible. Flagged boxes are coral in it, the confidential source violet.

**As a list.** Every trace links to the same events in the log ("See this as a list in the log"). That is the accessible equivalent (14.4).

### 10.5 The three flag patterns in a trace
**No source.** A **dotted seed ring** sits where the input should be (radius 9, dots about 1.5 thick with a constant pitch of about 5). The dots lengthen into dashes, then join the hot edge into the first node. Label under the ring: "no input found" in mono 11 `--flag`. The flagged node follows. Its explanation ("Nothing from outside the café asked for this…") is inside the box when it opens (10.8), not in a separate note.

**Didn't happen (changed in v2.1).** The focus of this path is **the thing that is missing**, not the promise. A commitment node ("Delivery by 9:00", sub-line "note · commitment", a normal white node with **no corner circle**) → a line that leaves it coral and **fades to grey** → a **"Not delivered" box** in the Missing state (10.3): dashed 2px `--flag` border, `--flag-bg`, the flag halo, the "Didn't happen" glyph badge, sub-line "nothing recorded by 9:00". This box is the one that carries the flag, opens to show the issue (10.8) and is where the camera ends. The travelling pulse dies out about three quarters of the way along the fading line: it never arrives. Colour change is smooth; never a hard cut. **This replaces the v2.0 ghost circle.** The dashed border plus the words carry the meaning, so nothing depends on colour or shape alone.

**Confidential broken.** The source node has a violet border and violet fill with the Confidential chip above it. A coral hot edge leaves it toward the recipient. On the line, where the protective layer breaks, sits the **"ring opens" glyph** in a 40 × 40 cream tile (radius 12). The recipient node is flagged (coral border, `--flag-bg`) with the "not cleared for this" tag below and "cleared for: open" in mono muted above. Sample: list (confidential) ──[ring opens]── PromoBox.

### 10.6 Sample data for building (café)
Inputs: Customer orders · Stock feed · Supplier emails (Beanco) · Bank and invoices. Doers: Ordering · Inventory · Purchasing · Finance · Marketing. Actions: "412 orders taken", "2 refunds over limit" (needs a look), "96 stock checks", "Reordered 12 kg beans", "Rewrote price list" (system · files), "57 invoices paid", "Paid NewCo €1,840" (flag), "Delivery by 9:00" (commitment, nothing followed), "Sent customer list to PromoBox" (flag, confidential).

### 10.7 The canvas (Decided in v2.1)
The trace sits in a **plain, slightly recessed, off-white well**: `--canvas-well` `#FDFCFA`, radius 16, shadow `--well`. Nothing else: no grid, no dots, no lines, no labels in the background. The nodes at `--elev-1` sit one step above it, which is the depth cue.

Tried and rejected by the designer (do not bring back): a darker cream with a dot grid, a Cartesian precision grid with crosses, and growth-ring contour lines with time labels.

### 10.8 A flag opens from its own box (Decided in v2.1)
Each flag has **one focal box** on the map: "Paid NewCo €1,840" (No source), "Not delivered" (Didn't happen), "Sent customer list to PromoBox" (Confidential broken). Mark it in the data (`main: true`); do not infer it from the column or the state.

When the flag is opened at level 3, **that box grows downward** to show the issue. No popover, no side card.
- Width stays the same. Height grows by about 176px over 500ms, after the reveal has reached it (10.9).
- Under a 1px `--flag-border` hairline: the flag's body copy (12/16, `--text-2`), then two small pill actions, 28 high: **See the trace** (ink, with the `zoom` icon; not shown on the trace screen itself) and **This was fine** (1px ink outline, with the `tick` icon). Once ticked, the actions are replaced by "Fine · Jacklyn 12:41" in muted text.
- The camera frames the path **including the room the open box needs**, so nothing jumps when it opens.
- The box keeps its 2px `--flag` border (dashed for Missing) and `--halo-flag` while open.

### 10.9 Following the path: the slow reveal (Decided in v2.1)
Opening a flag on the map follows its path from where it started to the flagged box. The designer's brief: **slow, smooth, a slow reveal. Never jumpy.**

Everything runs on one clock, so the camera, the line and the boxes cannot drift apart:

| Constant | Value | What it times |
|---|---|---|
| `LEAD` | 900ms | One glide in, to a view 14% closer than the final one and shifted a third of the way toward where the path starts |
| `STEP` | 1050ms | One branch of the path: the line draws from source to target while the pulse travels it |
| `WAKE` | 700ms | A box fading up as the line reaches it |

```text
0 ─────── LEAD ───────┬──── STEP ────┬──── STEP ────┬──── STEP ────┬─ +260ms ─ box opens (500ms)
camera: glide in      │ one unbroken drift out to the whole path (ends 400ms after the last branch)
line:                 │ branch 1 draws │ branch 2 draws │ branch 3 draws
pulse:                │ travels 1      │ travels 2      │ travels 3 (dies out on a fading line)
boxes: first box full │ next fades up as the line nears it, 0.6 × WAKE before the branch ends
```

- **Camera.** Two moves only, both eased in and out: the glide in, then a single continuous drift to the final framing that lasts as long as the line takes to draw. The camera never stops at each box.
- **Line.** Each branch is revealed from its source to its target (a clip that opens left to right), ease-in-out, one after the other.
- **Pulse.** A 10px white dot with a 2px `--coral` border and the `--pulse` glow travels each branch along its curve, fading in over the first 20% and out over the last 25%.
- **Boxes.** Boxes further along the path wait at 22% opacity and fade up to full, in place. **No scale, no bounce, no pop.**
- **Then** the flagged box opens (10.8).
- A three-branch path takes about 4.5 seconds from click to open box. A path can be replayed with "Follow the path again".
- In the mini trace (Flags inbox) the camera does not move; the line, pulse and boxes play with a 160ms lead.
- `prefers-reduced-motion`: the camera cuts to the final framing, the path is shown complete and the box is already open.
- To change the speed, change the three constants. Never change one delay on its own.

---

## 11. The three flags

**Decided.** The demo has exactly three flags. All are **rules** (deterministic). They share one colour (coral). The glyph tells them apart.

| | **No source** | **Didn't happen** | **Confidential broken** |
|---|---|---|---|
| Plain meaning | An agent acted on something that did not really happen: no input from outside the café started it | Something was meant to happen and didn't | A protective layer around confidential information was broken: it reached a party not cleared for it |
| Idea in one line | Nothing came before it | Nothing came after it | The layer snapped |
| Glyph | Dotted ring → line → dot | Dot and line fading to a dotted ghost circle | The ring opens |
| Focal box on the map (v2.1) | "Paid NewCo €1,840" | "Not delivered" (dashed, the missing step) | "Sent customer list to PromoBox" |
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
- A flag shown in short form opens **in place**: the same box grows to show the rest (9.4 for cards and the inbox, 10.8 for the map). Never a second card.
- Primary action **See the trace** opens the trace detail (12.2). Secondary action is the **tick**: "Resolve" marks the flag resolved and removes it from the open list. The record keeps it, with who ticked it and when.
- Confidential flags show the Confidential chip beside the flag chip and, in the trace, the not-cleared tag.
- Order in lists: open flags first, newest first. Resolved flags move to a "Resolved" tab, show a "Resolved" chip, and say who resolved them and when, with a quiet "Reopen".
- Ticking shows a toast, "Marked as fine", with one action: "Undo".
- The focus of a flag is **what went wrong, shown where it went wrong**. For "Didn't happen" that is the missing step, not the promise that came before it.

---

## 12. Key screens

All screens: desktop 1440 first. Header 64px tall, side padding 64, content max 1312. Light mode default.

**Page (all screens, v2.1).** The page wash from 4.5 behind everything; white cards on top.

**Header (all screens).** See 9.9. White bar; nav **Today · Week · Flags · Log**; alerts, "Export for auditor", and the account pill with the **Owner / Auditor** switch.

**Owner and Auditor (v2.1).** One app, two views of the same record. Owner is the default and lands on Today. Auditor lands on the Log and sees the mono details everywhere (rule id, event number, short hash under each flag; prev → hash under each timeline step).

### 12.1 Owner home: "Today at the café"
**For:** the owner. Glance, then act. **Principle:** nothing here should need explaining.
```
┌ Header ─────────────────────────────────────────────────────────────┐
│ ┌ DASHBOARD CARD (9.7) ───────────────────────────────────────────┐ │
│ │ Today at the café                     Sat 5 Dec · updated 2 min ago │ │
│ │ [Flagged 3]        [Resolved 0]        [Needs you 3]                │ │
│ │ line chart by the hour: flagged against resolved                   │ │
│ │ Each flag, by time                                        Show ›   │ │
│ └─────────────────────────────────────────────────────────────────┘ │
│ ┌ ONE CARD ───────────────────────────────┬───────────────────────┐ │
│ │ ⑂ The café map                          │ ▣ Needs you (3)  All flags → │ │
│ │ inputs → who did it → what they did     │ [flag card]           │ │
│ │ mostly grey ink; one warm path          │ [flag card]           │ │
│ │                                         │ [flag card]           │ │
│ └─────────────────────────────────────────┴───────────────────────┘ │
│ ┌ ▤ The record · last 4 events · See the whole log → ─────────────┐ │
└─────────────────────────────────────────────────────────────────────┘
```
- **Dashboard card first** (9.7). "Each flag, by time" lists one row per flag (time, what was flagged, status); clicking a row opens that flag on the map.
- **The map and Needs you are one card (v2.2).** Map on the left, Needs you as a side column 384 wide, separated by a 1px `--line` divider. Below 1280 the column moves under the map with the divider on top. The flag cards inside the column have no shadow. Do not float Needs you as loose cards next to the map: the designer found that scattered.
- The map is almost all ink and grey. The warm paths are the only colour on the screen.
- Clicking a flag chip or card scrolls the map into view and opens that flag on it: level 3, the slow reveal (10.9), then the box opens in place (10.8). The card for the flag being shown gets a `--flag-border` border.
- The map is the zoomable trace (10.4) with "Jump to" buttons for the open flags. Resolved flags leave "Jump to".
- Under the flag cards, "needs a look" findings are one quiet row on `--look-bg` with the triangle and a "judged" tag ("2 refunds went over your €40 limit"). Clicking it opens that branch on the map.
- **Empty state (no flags):** a one-line headline "Nothing needs you." with the sub-line "1,204 actions, all traced." and the `clear` glyph. No illustration. The map stays visible.
- **Loading:** grey node outlines with no text, edges drawn as thin grey lines. No spinners.
- **Error (can't reach the record):** one card, `--surface`, headline "We can't reach your record right now.", body "Nothing has been lost. We'll keep trying.", secondary button "Try again".

### 12.2 Trace detail
**For:** the owner deciding what to do about one flag. Reached from "See the trace".
```
Today › Finance paid NewCo €1,840                                  [🔍] [✓ Resolve] [↺ Walk back]
┌────────────────────────────────────────────┬────────────────────────┐
│ TRACE (focused on the flagged path only)    │ WHAT HAPPENED          │
│  [seed ring]──[payments]──[Paid NewCo]      │ 08:02:14 input.received │
│                                             │ 08:02:17 action.reorder │
│                                             │ 08:02:18 action.pay ◀   │
│                                             │ Why this was flagged:   │
│                                             │ "No order, invoice or…" │
└────────────────────────────────────────────┴────────────────────────┘
```
- Left (8 columns): the zoomable trace opened at level 3 for this flag, using the right pattern from 10.5. Other paths are removed, not dimmed. The reveal (10.9) plays on arrival and the flagged box opens (10.8). The owner can zoom out to see where the path sits in the day; "Back to the flag" returns.
- Right (4 columns): a vertical timeline of the events on this path in DM Mono with times. The flagged event is highlighted in `--flag-bg`. Below: "Why this was flagged" in plain words, then the rule name in mono muted: `rule · no-input`.
- Each timeline step opens that event in the log. A step that never happened is listed too, with a dotted marker and italic muted text ("no delivery recorded", "by 09:00").
- Actions: **See the trace** is the current view, so show it selected. **Resolve** (tick button with label). **Walk back** (secondary, `walk-back` icon) undoes the action where it can be undone; if not, disabled with the tooltip "This can't be undone from Canopy."
- For a **judged** link, add a "judged" tag and a line: "Canopy's model judged this link. Here are the events it used." with an expandable list.

### 12.3 Flags inbox (changed in v2.1)
**For:** the owner working through everything that needs a look.
- **One column, full width. No split view and no detail pane.** v2.0 had a list on the left and the selected flag as a separate card on the right; the designer replaced that with flags that open in place.
- Top: tabs **Open · Resolved · All**, each with its count in mono. Under them a filter row: flag type chips (No source, Didn't happen, Confidential broken), each toggleable. A chip that is on is `--flag` on `--flag-bg` with `--well`.
- Then the flags as a vertical list of cards, 12 apart. Closed: chips and meta on one line, the title, a chevron.
- **Clicking a flag opens that same card** (9.4): on the left the body, "Why this was flagged" and the two actions; on the right "The path", a mini trace 280 high showing the flag's pattern, which plays the reveal when the card opens. Below 1024 wide the two stack.
- Nothing is open until the owner opens one. Clicking the open card's header closes it.
- The address carries the tab, the filters and the open flag, so a flag can be linked to. Empty values stay out of the address.
- Empty state: "No flags in Open." with the `clear` glyph.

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
- **Export for auditor** downloads the record as a verifiable file. Built as JSON: every event with its `prev` and `hash` (**Proposed**; the format is still Open).
- **As built in v2.1:** filters for rule, level and party plus a search field, all kept in the address; the prev and hash values are really computed, so "chain intact" is true; a row can be linked to and is scrolled into view; the drawer (`--elev-3`) has "Open in trace" for events on a flag's path.
- Dense by design: row height 40, but still on cream, with no stripes.
- **Rules breached, first (v2.2, Decided).** Above the filters and the table sits a card titled **Rules breached** (9.11, `rules` icon) with "6 to review this week · 3 still need the owner". Inside, one panel per breached rule (two or three across): a `--flag-bg` head with the flag glyph, the flag name, "rule · no-input" in mono and ×N; under it one row per event (day, time, summary, "Needs you" or "Resolved"). Clicking a row opens that event in the side panel. The panel ignores the filters, so no breach is ever hidden. It also notes how many events were judged by the model. Nothing breached: the `clear` glyph and "No rule was breached today."
- **Which days (v2.2).** A row of buttons under the title: **Whole week**, then each day up to **Today**. Event numbers restart each day, so a link to an event outside today carries its day. The whole week is paged; the hash chain runs on from one day to the next.
- **Trace in the side panel (v2.2, Decided).** "Open in trace" does **not** navigate. It unfolds the mini trace inside the event panel, which widens from 460 to 620 while the trace is open; the button then reads "Hide the trace". A small "Full screen →" link goes to the trace detail (12.2) for anyone who wants it.

### 12.5 Onboarding (stub)
**Proposed, outline only.** Three steps, one per screen, centred card 560 wide on cream:
1. **Connect what runs your café.** List of tools with the `agent` icon, a Connect button each.
2. **Set who can see what.** Information levels (11.1) and the clearance table, with defaults.
3. **Choose what Canopy watches.** The three flags as toggles, all on, each with its glyph and one line of meaning.
End: "You're set. Canopy is watching." and a primary "Open Today". Progress is a thin ink line of three segments at the top.

### 12.6 Landing page (for hero use of imagery)
Hero: wordmark top left, nav right. Headline (`display` 56/60, light) left, lead (`lead`) under it, one primary button "See it work". The branch illustration (8.1) on the right in its rounded wash. Below: the three flags as three cards with their glyphs and one sentence each. **Open:** the headline copy. Do not use the word "agent" as a label in the product shots.

### 12.7 Week (rebuilt in v2.2)
**For:** the owner looking back over the week. Two jobs: see the whole week's record, and see any issue that happened more than once. Reached from **Week** in the header. It has the same structure as Today, section for section.
```
┌ Header ─────────────────────────────────────────────────────────────┐
│ ┌ DASHBOARD CARD (9.7) ───────────────────────────────────────────┐ │
│ │ This week at the café                 Mon 30 Nov to today, Sat 5 Dec │ │
│ │ [Flagged 6]        [Resolved 3]        [Needs you 3]                │ │
│ │ line chart by the day: flagged against resolved                    │ │
│ │ Day by day                                                Show ›   │ │
│ └─────────────────────────────────────────────────────────────────┘ │
│ ┌ ONE CARD ───────────────────────────────┬───────────────────────┐ │
│ │ ⑂ The week map                          │ 🔔 Recurring issues [×3][×2] │ │
│ │ the same zoomable trace,                │ [recurring issue card] │ │
│ │ with the week's counts                  │                       │ │
│ └─────────────────────────────────────────┴───────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```
- **Dashboard card** (9.7), with the week's totals and the chart by day. "Day by day" (closed by default) is a table: Date, Flagged, Resolved, Status ("1 needs you", "Resolved", "Clear", "Not yet"). Today's row opens Today; an earlier day opens that day's record in the Log. A day that has not happened is faded with dashes.
- **The week map and Recurring issues are one card (v2.2, Decided),** laid out exactly like the map and Needs you on Today: map on the left, a side column 384 wide, a 1px `--line` divider, the column moving under the map below 1280.
- **Recurring issues column.** The section title and the issue buttons sit **on the same line**. In the side column the buttons are compact (glyph, ×N and the coral dot; the name is in a tooltip and for screen readers); when the column is under the map they show the full name. Under them one caption line, then the one chosen card (9.10). "Show on the map" opens that flag on the map beside it.
- **The week map.** The same trace component with the week's numbers: "2,556 orders taken", "330 invoices paid". The layout, the states, the zoom levels and the controls are identical to Today. The root of the breadcrumb reads "Whole week". A box for a recurring issue carries ×N.
- **Opening a group shows its days**, not single actions: six rows, newest first. Today's row has an ink border and opens Today; an earlier day opens that day's record.
- **Flags on the week map** are the flags that are still open, plus any recurring issue even when today's occurrence is resolved. Their sub-line carries the day ("finance · pay · Sat"). They open the same way: the slow reveal, then the box opens in place.
- **The numbers must agree.** Every day is counted from that day's record, so Week, Today and the Log always show the same figures. The week total is the sum of its days.
- Counts are written as words with the right plural: "1 bean reorder", "8 bean reorders", "No newsletters sent".

---

## 13. Voice and copy

Calm, plain, owner first. Short sentences. Say what happened.

1. **Never use the word "agent" as a label** on nodes, log rows, cards or table headers. Say what it did or the function: "Finance", "Ordering", "payments", "newsletters". The log column header is **by**. (Marketing copy may need a word for the AI doing the work. **Open.**)
2. **Who did it, then when.** "Today 08:02 · Finance", never "agent finance at 08:02".
3. **Verbs that are calm.** "Paid", "Sent", "didn't happen", "couldn't be reached". Not "violated", "breach", "unauthorized access", "alert". **One exception (v2.2):** the auditor's Log has a panel titled "Rules breached", the designer's own wording for that screen; owner screens keep the calm verbs.
4. **Name the amount and the party.** "Paid NewCo €1,840" beats "A payment was made".
5. **Flag titles are sentences** ending without a full stop: "Finance paid NewCo €1,840".
6. **Flag bodies say why** in one or two sentences, with no jargon: "Nothing from outside the café asked for this."
7. **Two actions only on a flag:** "See the trace" and "Resolve". A flag the owner has dealt with is **"resolved"** (v2.2), never "ticked as fine" or "fine".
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
/* Canopy design tokens · v2.1
   v2.1 adds: --ink-hover, depth (elevation, well, press, halo, pulse), the trace canvas and the page wash.
   No v2.0 value has changed.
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
  --ink-hover:      #2C2B33;   /* v2.1 · primary button hover */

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

  /* ---- Depth (v2.1, replaces "almost no shadows"): warm-tinted, three steps ---- */
  --elev-1:         inset 0 1px 0 rgb(255 255 255 / 0.9), 0 1px 2px rgb(30 29 36 / 0.05), 0 3px 8px -3px rgb(84 54 24 / 0.08);     /* resting: cards, nodes, header */
  --elev-2:         inset 0 1px 0 rgb(255 255 255 / 0.9), 0 2px 4px rgb(30 29 36 / 0.05), 0 12px 28px -10px rgb(84 54 24 / 0.18);  /* raised: hover, selected, scrolled header */
  --elev-3:         inset 0 1px 0 rgb(255 255 255 / 0.9), 0 4px 10px rgb(30 29 36 / 0.06), 0 28px 56px -16px rgb(84 54 24 / 0.28); /* floating: menus, toasts, drawer, canvas controls */
  --well:           inset 0 2px 6px rgb(84 54 24 / 0.07), inset 0 0 0 1px var(--line);                                             /* recessed: trace canvas, inset panels */
  --press:          inset 0 2px 4px rgb(30 29 36 / 0.18);                                                                          /* pressed primary button */
  --halo-flag:      0 0 0 4px rgb(242 120 154 / 0.14), 0 6px 18px -6px rgb(184 49 95 / 0.28);                                      /* the flagged box only */
  --pulse:          0 0 0 3px rgb(242 120 154 / 0.22), 0 0 14px 2px rgb(247 162 75 / 0.6);                                         /* the dot that travels a flag's path only */

  /* ---- Trace canvas (v2.1): plain, off-white, recessed with --well. No texture. ---- */
  --canvas-well:    #FDFCFA;

  /* ---- Page wash (v2.1): mostly cream; scrolls with the page, never fixed. Only behind the page. ---- */
  --sky:            #DFE9F5;
  --peach:          #FBE2D0;
  --page-wash:      radial-gradient(120vw 70vh at 0% 0%, rgb(223 233 245 / 0.75), transparent 70%),
                    linear-gradient(180deg, var(--cream) 0, var(--cream) 55vh, #FCF1E7 130vh, var(--peach) 230vh);

  /* ---- Motion (v2.1): the slow reveal along a flag's path. Change these, never a single delay. ---- */
  --trace-lead:     900ms;     /* the glide in */
  --trace-step:     1050ms;    /* one branch: line draws, pulse travels */
  --trace-wake:     700ms;     /* a box fading up as the line reaches it */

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
  /* v2.1 depth and page wash have no dark values yet (open). Use flat --bg and borders only. */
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

### 14.2 Tailwind

**As built in v2.1 (Tailwind CSS v4).** There is no `tailwind.config.js`. The tokens live as CSS variables in the app's stylesheet and are registered in an `@theme inline` block, which is what creates the classes. The shadcn variables (`--background`, `--primary`, `--border`…) point at the Canopy tokens.

| Token | Class |
|---|---|
| `--elev-1` / `--elev-2` / `--elev-3` | `shadow-elev-1` / `shadow-elev-2` / `shadow-elev-3` |
| `--well`, `--press`, `--halo-flag`, `--pulse` | `shadow-well`, `shadow-press`, `shadow-halo-flag`, `shadow-pulse` |
| `--canvas-well` | `bg-well`, and the `canvas-well` utility (fill plus `--well`) |
| `--ink-hover` | `bg-ink-hover` |
| `--surface`, `--surface-inset` | `bg-surface`, `bg-inset` |
| `--text-2`, `--text-muted` | `text-copy`, `text-subtle` |
| `--page-wash` | Set once on `body`. No class |

Tailwind's default numeric spacing scale is kept (it is already on 4s). The type scale is registered as `text-display`, `text-h1` … `text-caption`, `text-chip`, plus `text-data` 12/16, `text-data-sm` 11/16 and `text-data-xs` 10/12 for DM Mono. Named animations: `draw-once` (a branch drawing), `travel` and `travel-fade` (the pulse), `arrive` (a box fading up), `rise-in` (things appearing). In the app the three motion timings are constants in the trace component (`LEAD`, `STEP`, `WAKE`); `--trace-lead`, `--trace-step` and `--trace-wake` in `tokens.css` carry the same values for other stacks.

**For Tailwind v3 projects (Proposed mapping, from v2.0).** Add `boxShadow: { 'elev-1': 'var(--elev-1)', … }` to the config below.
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

### 14.3b Rules for developers (new in v2.1)
These keep the screens consistent. They are how the app is built today.
1. **One trace component.** Today, Week, Trace detail and the Flags inbox all use the same component, with a focus (all, a doer, a group, a flag), a size (full or mini) and a scope (day or week). Never build a second trace.
2. **One motion clock.** The camera, the line, the pulse and the boxes take their timings from `LEAD`, `STEP` and `WAKE` (10.9).
3. **One focal box per flag,** marked in the data. The glyph badge, the halo, the opening and the camera all key off it.
4. **Open in place.** A flag's detail lives inside its own box, closed with `inert`. No separate detail card anywhere.
5. **One record.** Every count on the map, the dashboards, the week and the log is computed from the same list of events, so numbers always agree. The hash chain is really computed.
6. **Only the depth tokens** in 6.4. No one-off shadows.
7. **Supplied SVGs only** for the logo, icons, verdicts and flag glyphs, rendered through one glyph component.
8. **State in the address** for tabs, filters, the open flag and the open log row. Empty values stay out of it.
9. The page wash is on `body` and scrolls with the page.
10. **One dashboard** (v2.2). Today and Week share the number card, the line chart and the closed table; Today feeds them hours, Week feeds them days.
11. **One meaning of "resolved"** (v2.2), decided in one place: what the owner resolved today, and everything from earlier days. Every count and mark uses it.
12. **One source for recurring issues** (v2.2): same rule and same function, at least `REPEAT_MIN` (2) times, resolved ones still counting. The Week card, the buttons and the map badge all read it.
13. **The record is built per day** (v2.2) and joined for the week. Event numbers restart each day, so anything pointing at an event outside today carries its day.
14. **Section titles** come from one component (9.11); **closed tables** from one component (9.12).
15. **Today and Week have the same skeleton** (v2.2): dashboard card, then one card holding the map and its side column. Change one, change the other.

### 14.4 Accessibility
- Meet WCAG 2.2 AA. Contrast table is in 4.3.
- Never carry meaning by colour or shape alone: flags have glyph, word and a tag.
- All interactive targets at least 40 × 40.
- The trace must have an accessible equivalent: a list view of the same events (the log), reachable from every trace.
- Respect `prefers-reduced-motion` (everything is switched off and the end state is shown, including the slow reveal) and `prefers-color-scheme`.
- Anything that opens in place uses `aria-expanded` on its header and `inert` on its closed content.
- The map is a labelled group; every box is a button with a spoken label ("Paid NewCo €1,840. finance · pay. Flagged").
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

**Decided in v2.1 (closed, do not reopen without the designer):**
1. Depth: the three-step warm elevation scale replaces "almost no shadows" (6.4).
2. Page: mostly cream, with a subtle wash that shifts on scroll; white header (4.5, 9.9).
3. Trace canvas: plain off-white, recessed (10.7).
4. The trace is one zoomable map with three levels (10.4).
5. Flags open in place, on the map and in the inbox (9.4, 10.8, 12.3).
6. Opening a flag is a slow reveal along its path (10.9). The designer likes this animation; keep it slow and continuous.
7. "Didn't happen": the missing step is the focus, as a dashed box; the commitment box has no corner circle (10.5).
8. The hover, pressed and selected states in 9.1 and 9.3.
9. The Week screen is the same zoomable map with the week's counts (12.7).

**Decided in v2.2 (closed, do not reopen without the designer):**
1. Today and Week open with the same dashboard: Flagged, Resolved, Needs you, a line chart, a closed table (9.7).
2. The icon on a number card sits in its top right corner (9.7).
3. Big section titles with icons on every screen (9.11). Tables closed until opened (9.12).
4. Needs you lives in the café map's card; Recurring issues lives in the week map's card, its buttons on the title's line (12.1, 12.7).
5. One recurring issue card at a time, switched by buttons (9.10).
6. The word is "resolved" (13).
7. The Log shows rules breached first, and opens the trace inside its side panel (12.4).
8. A recurring issue is the same flag from the same function twice or more in the week. The threshold of 2 is the approved default and may change.

**Tried and rejected by the designer (do not propose again):**
| Idea | Why it went |
|---|---|
| Flat surfaces with no shadows | "Not polished enough", no depth, not realistic |
| Trace canvas in darker cream with a dot grid | Did not like it |
| Trace canvas with a Cartesian precision grid and crosses | Too sterile; lost the nature side of Canopy |
| Trace canvas with growth-ring contour lines and time labels | Asked for the lines and the labels to be removed after seeing them |
| A strong blue-to-peach gradient across the whole page | Too much; the page should be predominantly cream |
| Flags inbox as a list plus a separate detail card | The issue should expand from its own box |
| A fast path animation, camera stopping at each box, boxes popping | Too jumpy; it should feel like a slow reveal |
| Grey day cards on Week with a volume bar and an action count | Overwhelming; she only needs the date, the number flagged and the number resolved |
| Recurring issues as a stack of cards, one per issue | Too many cards; switch between them with buttons instead |
| "Keeps happening" as the section name, "ticked as fine" as the state | Renamed "Recurring issues" and "resolved" |
| Needs you as loose cards next to the map; Recurring issues as its own block above the map | Everything looked scattered; each belongs in its map's card |
| Small uppercase labels as section headings | Too faint; headings must be bigger and clearer |
| Leaving the Log to see a trace | The trace should open in the side panel |
| The corner circle on the commitment box, and the promise as the focus of "Didn't happen" | The missing delivery should be the focus |

**Open (ask the designer):**
1. The word to use for the AI doers in marketing copy, given "agent" is banned as a label.
2. Export format for "Export for auditor". Built as JSON for now.
3. Whether the landing page needs product screenshots.
4. Confirm the stack and the breakpoints. Built with React, TypeScript, Tailwind v4 and shadcn/ui; layouts change at 768 and 1280.
5. Dark mode: surface values are still "proposed", and depth and the page wash have no dark values.
6. Onboarding is a stub only.
7. Week: which day the week starts on (built Monday to Sunday), and whether earlier one-off flags should appear on the week map (only open flags and recurring issues do today). A past day opens its record in the Log (built, not yet confirmed by the designer). The Log panel also mentions events judged by the model, and its side panel widens for the trace: both built, not yet confirmed.
8. Walk back: the button exists and shows a confirmation; what it really does for each kind of action is not designed.

**Known gaps (extend, then record here):**
- The compact issue buttons in the Week side column show only the glyph and ×N; with more than two or three recurring issues they wrap under the title.
- Layouts below 768 are not designed. The screens stack, but nothing has been drawn or reviewed for phones.
- Muted text on the lower, peach part of long pages can fall below AA (4.5). Not audited screen by screen.
- Resolved flags and the Owner / Auditor choice last only for the visit; nothing is saved yet.
- The sample data is one café morning (06:30 to 10:30, 1,204 events). The record is now built per day for the whole week; Monday to Friday are invented, including the three earlier resolved flags (missed deliveries on Tuesday and Thursday, a payment with no source on Thursday) that make the two recurring issues.
- "updated 2 min ago" is a fixed label.
- Loading skeletons (12.1) are specified but not built, because the sample data loads at once.
- No illustration for empty states by decision. Use text and the `clear` glyph.
- "Stopped" and real-time guardrails are vision and stay out of the demo and the deck.

**Source boards** (in the original canvas): "Logo: final set v2", "Design system: the three flags", "Flags: variations" and "Design system v1" (trace and branch). The decisions in this file supersede the boards where they differ: node height 56 not 54, spacing and radius on 4s, "Who did it" not "Agents", the ring-opens glyph for confidential broken. (v2.0 also said "ghost circle not ghost box"; v2.1 replaces the ghost circle with the dashed "Not delivered" box, see 10.5.)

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
