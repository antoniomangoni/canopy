# Canopy app

The owner's and auditor's screens. Vite, React and TypeScript, styled only with the designer's tokens and SVGs in [`../design-system`](../design-system/DESIGN_SYSTEM.md).

## Run it

```bash
cd app
npm install
npm run dev
```

It opens at http://localhost:5173. With no settings it shows **seed data**: mock rows built from [`supabase/seed.sql`](../supabase/seed.sql), so no database or Docker is needed. The header tag says which source is in use.

## Point it at Supabase

Copy `.env.example` to `.env.local` and fill in the project URL and the **anon** key. Never the service key: the app only reads the views and calls `review()` ([data contract](../docs/data-contract.md)). Optional: `VITE_BUSINESS_ID` (default `harbour`) and `VITE_REVIEWER` (default `dana`).

## Where things are

| Path | What |
|---|---|
| `src/data/index.ts` | The only door to data: one function per view, plus `review()`. Supabase when configured, mock otherwise |
| `src/data/types.ts` | Row types for each view, as in the data contract. Change them with the contract |
| `src/data/mock/` | The seed's tables (`seed.ts`) and the views built from them (`views.ts`). Keep `seed.ts` in step with `seed.sql` |
| `src/design.tsx` | Bridge to `design-system/`: inlines glyphs so ink follows the theme; maps flag rules to their name, glyph and copy |
| `src/components/TraceMap.tsx` | The trace (DESIGN_SYSTEM.md section 10): tapered S-curve edges, node states, the seed ring and ghost circle |
| `src/maps.ts` | View rows → trace-map nodes and edges, for the whole café or one flag's path |
| `src/pages/` | Today (12.1), Week (Proposed, below), Flags (12.3, simplified), Flag detail (12.2), Log (12.4) |

## Notes

- Reviews made against the mock live in memory and reset on reload.
- The design system's sample café (Ordering, Finance, NewCo) differs from the seed's (Juno, Pip, Wren). The screens show whatever the views return.
- Backend rule names map to the designer's flags in `src/design.tsx`: `unsourced_action` → No source, `unfollowed_commitment` → Didn't happen, `disclosure` → Confidential broken.

## Proposed screens (not in DESIGN_SYSTEM.md yet; for the designer to review)

- **Week** (`/week`): history and what built up over it.
  - *History:* a grid of days (columns) by lane (From outside, then each agent), with each event in its day and flagged events in flag colours, plus a "Paid out" row of daily totals.
  - *What built up:* each flag drawn as a thread across the same days, so a pattern spread over several days reads at once: the rule set on Monday, Sam late a 1st, 2nd and 3rd time, then a dashed line into a ghost circle, "nothing followed". A judged link on a step (here, the third late arrival meeting the rule) gets a tangerine ring and its rationale in the step list.
  - Shows the record's whole span when it is 10 days or less, otherwise pages by 7 days.
