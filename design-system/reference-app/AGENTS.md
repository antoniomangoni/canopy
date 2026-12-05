<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI gateway.** Keep model calls on Lovable's gateway, and keep
  `LOVABLE_API_KEY` out of browser code.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `add_connector` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->

## Canopy
- Design tokens live in `src/styles.css` as the Canopy v2.0 hex values (not oklch): they are the designer's decided values; shadcn variables point at them.
- Depth uses only the `shadow-elev-1/2/3`, `shadow-well`, `shadow-halo-flag` and `shadow-pulse` tokens (amended section 6.4); never ad-hoc shadows, so elevation stays a three-step scale.
- The page background is `--page-wash` on `body`, sized in viewport heights and scrolling with the page (never `fixed`), so it shifts as the page scrolls; surfaces (header, cards) stay flat white.
- Canopy icons, verdicts and flag glyphs render through `components/canopy/Glyph.tsx` from the supplied SVGs in `src/assets/canopy`; never redraw them or use another icon set for these meanings.
- The trace is one component, `components/canopy/TraceCanvas.tsx` (HTML nodes over an SVG edge layer, d3-zoom camera, `Focus` = all | doer | group | flag); every screen reuses it so zoom levels behave the same everywhere.
- `TraceCanvas` takes `scope` (day | week): `getMap(scope)` builds both from the same node layout, and week counts come from `src/lib/canopy/week.ts`, which counts every day from that day's record so Week, Today and the Log agree.
- Flag motion in `TraceCanvas` runs on one clock (`LEAD`, `STEP`, `WAKE`): camera stops, edge draw, pulse and box arrival all derive their delays from it; change the constants, never one delay alone.
- A flag's focal box is the map node with `main: true` (glyph badge, shell, expansion, camera target all key off it, not column or state).
- A flag's detail opens inside its own box (grid-rows 0fr to 1fr with `inert` when closed), on the map and in the Flags inbox; no separate detail card.
- All sample data derives from `src/lib/canopy/record.ts` (seeded, hash-chained); map counts, summaries and flags read from it so numbers always agree.
- The record is built per day (`getRecord(day)`, `DAYS`, `TODAY`; `getWeekRecord()` joins them) from one `DaySpec` table; event numbers restart each day, so anything addressing an event outside today carries its day (`rowId`, `/log?day=`), and the hash chain runs on from the previous day.
- Repeating issues come only from `src/lib/canopy/repeats.ts` (`findRepeats`: same rule + same function, `REPEAT_MIN` times, ticked ones still count); the Week screen, day strip and week map all read it so they never disagree.
- Search params use hand-written `validateSearch` returning optional keys (the zod adapter mis-types with zod 4 here); empty values stay out of the URL.
- Demo state (ticked flags, owner/auditor view) is session-only in `src/lib/canopy/store.ts`; no backend yet.
- The Today and Week dashboards share `components/canopy/Dashboard.tsx` (`Stat`, `TrendChart`); Today feeds it hours from `getDayHours()`, Week feeds it days, so the two never drift apart in look or meaning.
- "Resolved" is decided only by `isResolved` in `store.ts` (session ticks for today, earlier days already resolved); every count and mark uses it.
- The Week screen keeps the chosen recurring issue in the `issue` search param so one card shows at a time and the choice survives a reload.
- Section headings use `SectionTitle` (`canopy/ui.tsx`); `Overline` is only for small labels inside a panel, so headings match on every screen.
- Dashboard tables sit in `Reveal` (`canopy/Dashboard.tsx`), closed by default, the same disclosure pattern as flag detail.
- The Log's "Rules breached" panel reads `getWeekFlags()` for the days on show, ignoring filters, so no breach is hidden; its trace opens in the event drawer (`TraceCanvas variant="mini"`), never by navigating.
