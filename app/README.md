# Canopy app

The owner's screens, kept minimal: at a glance, what happened and whether anything broke a rule. Vite, React and TypeScript, styled only with the tokens and SVGs in [`../design-system`](../design-system/DESIGN_SYSTEM.md).

## Run it

```bash
cd app
npm install
npm run dev
```

With no settings it shows **seed data** (mock rows built from [`supabase/seed.sql`](../supabase/seed.sql)). To read Supabase, copy `.env.example` to `.env.local` and fill in the URL and the **anon** key. Optional: `VITE_BUSINESS_ID` (default `harbour`), `VITE_REVIEWER` (default `dana`).

## Screens

| Screen | What it shows |
|---|---|
| Day | One day's events only, as chains read left to right: where each started, then every step after it, with the time and who did it on each box. Flagged boxes are coral and open their flag; any other box lights up its chain |
| Connections | Who talks to whom over the whole record. Click a node to see only its connections; a red line or row opens its flag |
| Flags | The rules broken, each with its chain and one action: "This was fine". `?flag=<id>` scrolls to one |
| Log | The event log as stored, with the hash chain |

## Where things are

| Path | What |
|---|---|
| `src/data/` | The only door to data: one function per view, plus `review()`. Supabase when configured, mock otherwise |
| `src/lineage.ts` | Groups events into chains across days (used by Flags) and the short node labels |
| `src/record.ts` | Loads every view once, so all screens agree |
| `src/components/Lineage.tsx` | Draws one flag's chain on the Flags page |
| `src/design.tsx` | Bridge to `design-system/`: glyphs, flag rule names and copy, date formats |
