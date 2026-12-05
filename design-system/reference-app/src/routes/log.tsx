import { createFileRoute, Link } from "@tanstack/react-router";
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";

import { Glyph } from "@/components/canopy/Glyph";
import { exportRecord, SHELL } from "@/components/canopy/Header";
import { ChainFooter, LogHead, LogRow, rowId } from "@/components/canopy/LogRow";
import { TraceCanvas } from "@/components/canopy/TraceCanvas";
import { Btn, Card, JudgedTag, Overline, SectionTitle } from "@/components/canopy/ui";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { FLAGS, flagForRule, getWeekFlags } from "@/lib/canopy/flags";
import {
  byNumber,
  DAYS,
  dayOf,
  getRecord,
  getWeekRecord,
  short,
  TODAY,
  verifyChain,
  type CanopyEvent,
} from "@/lib/canopy/record";
import { isResolved, useFine } from "@/lib/canopy/store";
import { COUNT_KEYS, COUNTED, countName, type MapCounts } from "@/lib/canopy/week";
import { cn } from "@/lib/utils";

interface LogSearch {
  /** "all" for the whole week, a day such as "tue", or left out for today. */
  day?: string;
  event?: number;
  /** In the whole week, the day the opened event belongs to. */
  on?: string;
  /** One of the counts on the map, such as "orders". */
  what?: string;
  rule?: string;
  level?: string;
  party?: string;
  q?: string;
}
type LogState = Required<LogSearch>;

// Empty values stay out of the address.
function clean(v: Partial<LogState>): LogSearch {
  const out: LogSearch = {};
  const earlier = (k: string | undefined) => {
    const i = k ? dayOf(k) : null;
    return i !== null && i !== TODAY;
  };
  if (v.day === "all" || earlier(v.day)) out.day = v.day as string;
  if (out.day === "all" && earlier(v.on)) out.on = v.on as string;
  if (v.what && (COUNT_KEYS as readonly string[]).includes(v.what)) out.what = v.what;
  if (v.event && Number.isInteger(v.event) && v.event > 0) out.event = v.event;
  if (v.rule) out.rule = v.rule;
  if (v.level) out.level = v.level;
  if (v.party) out.party = v.party;
  if (v.q) out.q = v.q;
  return out;
}
const text = (v: unknown) => (typeof v === "string" ? v : typeof v === "number" ? String(v) : "");

export const Route = createFileRoute("/log")({
  validateSearch: (raw: Record<string, unknown>): LogSearch =>
    clean({
      day: text(raw["day"]),
      on: text(raw["on"]),
      what: text(raw["what"]),
      event: Number(raw["event"]),
      rule: text(raw["rule"]),
      level: text(raw["level"]),
      party: text(raw["party"]),
      q: text(raw["q"]),
    }),
  head: () => ({
    meta: [
      { title: "The record · Canopy" },
      { name: "description", content: "Every event at the café, today or across the week, append-only and hash-chained, ready to hand to an auditor." },
      { property: "og:title", content: "The record · Canopy" },
      { property: "og:description", content: "Every event at the café, today or across the week, append-only and hash-chained, ready to hand to an auditor." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: LogPage,
});

const RULES = [
  ["no-input", "no-input"],
  ["promise-kept", "promise-kept"],
  ["not-cleared", "not-cleared"],
  ["judged", "judged by the model"],
  ["any", "any rule or judgement"],
] as const;
const LEVELS = ["open", "partners", "confidential"] as const;
const PAGE = 1500;

function Filter({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: ReadonlyArray<readonly [string, string]>;
  onChange: (v: string) => void;
}) {
  return (
    <Select value={value || "all"} onValueChange={(v) => onChange(v === "all" ? "" : v)}>
      <SelectTrigger
        aria-label={`Filter by ${label}`}
        className={cn(
          "h-10 w-auto min-w-32 gap-2 rounded-sm border-line-strong bg-surface font-mono text-data shadow-elev-1",
          value && "border-ink",
        )}
      >
        <span className="text-subtle">{label}</span>
        <SelectValue />
      </SelectTrigger>
      <SelectContent className="rounded-md border-line font-mono shadow-elev-3">
        <SelectItem value="all" className="text-data">
          all
        </SelectItem>
        {options.map(([v, l]) => (
          <SelectItem key={v} value={v} className="text-data">
            {l}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function LogPage() {
  const found = Route.useSearch();
  const search: LogState = {
    day: found.day ?? "",
    on: found.on ?? "",
    what: found.what ?? "",
    event: found.event ?? 0,
    rule: found.rule ?? "",
    level: found.level ?? "",
    party: found.party ?? "",
    q: found.q ?? "",
  };
  const navigate = Route.useNavigate();
  const whole = search.day === "all";
  const day = whole ? TODAY : (dayOf(search.day) ?? TODAY);
  const record = whole ? getWeekRecord() : getRecord(day);
  const chain = useMemo(() => verifyChain(record), [record]);
  const what = search.what ? COUNTED[search.what as keyof MapCounts] : null;
  /** The day the opened event belongs to. */
  const openDay = whole ? (dayOf(search.on) ?? TODAY) : day;
  const parties = useMemo(
    () => [...new Set(record.map((e) => e.party).filter((p): p is string => !!p))].sort(),
    [record],
  );

  const rows = useMemo(() => {
    const q = search.q.trim().toLowerCase();
    return record.filter((e) => {
      if (what && !what(e)) return false;
      if (search.rule === "judged" && !e.judged) return false;
      if (search.rule === "any" && !e.rule && !e.judged) return false;
      if (search.rule && search.rule !== "judged" && search.rule !== "any" && e.rule !== search.rule)
        return false;
      if (search.level && e.level !== search.level) return false;
      if (search.party && e.party !== search.party) return false;
      if (q && !`${e.n} ${e.time} ${e.by} ${e.kind} ${e.summary} ${e.hash}`.toLowerCase().includes(q))
        return false;
      return true;
    });
  }, [record, what, search.rule, search.level, search.party, search.q]);

  // A week is several thousand rows: show them a page at a time, always far enough
  // to include the opened event.
  const scopeKey = [search.day, search.what, search.rule, search.level, search.party, search.q].join("|");
  const [more, setMore] = useState({ key: scopeKey, n: PAGE });
  const at = search.event ? rows.findIndex((e) => e.n === search.event && e.day === openDay) : -1;
  const limit = Math.max(more.key === scopeKey ? more.n : PAGE, at + 50);
  const shown = rows.length > limit ? rows.slice(0, limit) : rows;

  const set = useCallback(
    (patch: Partial<LogState>) =>
      void navigate({ to: ".", search: (p) => clean({ ...p, ...patch }), replace: true, resetScroll: false }),
    [navigate],
  );
  const select = useCallback(
    (n: number, d: number) => set({ event: n, on: whole ? (DAYS[d]?.key ?? "") : "" }),
    [set, whole],
  );
  const selected = search.event ? byNumber(search.event, openDay) : null;
  // The trace opens inside the side panel, for the event it was opened on.
  const [traceFor, setTraceFor] = useState<string | null>(null);
  const traceOpen = !!selected && traceFor === rowId(selected);

  // What was breached in the days on show, rule by rule, newest first.
  const fine = useFine();
  const breaches = useMemo(() => {
    const flags = getWeekFlags().filter((f) => whole || f.day === day);
    return FLAGS.map((flag) => ({
      flag,
      items: flags.filter((f) => f.rule === flag.rule).reverse(),
    })).filter((g) => g.items.length > 0);
  }, [whole, day]);
  const breached = breaches.reduce((n, g) => n + g.items.length, 0);
  const waiting = breaches.reduce(
    (n, g) => n + g.items.filter((f) => !isResolved(f, fine)).length,
    0,
  );
  const judged = useMemo(() => record.filter((e) => e.judged).length, [record]);
  const scopeName = whole ? "this week" : day === TODAY ? "today" : `on ${DAYS[day]?.label ?? ""}`;
  const review = (n: number, d: number) => {
    select(n, d);
    // once the row is on the page, bring it beside the panel
    window.setTimeout(
      () =>
        document
          .getElementById(rowId({ day: d, n }))
          ?.scrollIntoView({ block: "center", behavior: "smooth" }),
      120,
    );
  };
  const filtered = !!(search.what || search.rule || search.level || search.party || search.q);

  // Arriving with an event in the address: bring its row into view once.
  useEffect(() => {
    if (!search.event) return;
    // The router restores scroll after the page renders, so try a few times
    // until the row is in view, and stop as soon as the reader scrolls.
    const id = rowId({ day: openDay, n: search.event });
    let stopped = false;
    const stop = () => {
      stopped = true;
    };
    const bring = () => {
      const row = document.getElementById(id);
      if (stopped || !row) return;
      const { top, bottom } = row.getBoundingClientRect();
      if (top < 64 || bottom > window.innerHeight) row.scrollIntoView({ block: "center" });
    };
    const timers = [150, 500, 1000].map((ms) => window.setTimeout(bring, ms));
    window.addEventListener("wheel", stop, { passive: true, once: true });
    window.addEventListener("touchstart", stop, { passive: true, once: true });
    return () => {
      timers.forEach((t) => window.clearTimeout(t));
      window.removeEventListener("wheel", stop);
      window.removeEventListener("touchstart", stop);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => ev.key === "Escape" && set({ event: 0, on: "" });
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [set]);

  return (
    <div className={cn(SHELL, "flex flex-col gap-4 pt-6 pb-16 transition-[padding] duration-200", selected && (traceOpen ? "xl:pr-[644px]" : "xl:pr-[484px]"))}>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
        <div className="flex flex-col gap-2">
          <Overline>The record · append-only, hash-chained</Overline>
          <h1 className="text-h2 font-light text-ink">Log</h1>
          <ChainFooter state={chain} total={record.length} />
          <div role="group" aria-label="Which days to show" className="flex flex-wrap items-center gap-1 pt-1">
            {[
              { key: "all", label: "Whole week" },
              ...DAYS.slice(0, TODAY + 1).map((d, i) => ({
                key: i === TODAY ? "" : d.key,
                label: i === TODAY ? "Today" : d.label,
              })),
            ].map((d) => (
              <Btn
                key={d.key}
                variant={search.day === d.key ? "selected" : "quiet"}
                aria-pressed={search.day === d.key}
                onClick={() => set({ day: d.key, event: 0, on: "", what: "" })}
                className="h-8 px-3 text-caption"
              >
                {d.label}
              </Btn>
            ))}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="search"
            value={search.q}
            onChange={(e) => set({ q: e.target.value })}
            placeholder="Search the record"
            aria-label="Search the record"
            className="h-10 w-52 rounded-sm border border-line-strong bg-surface px-3 text-body-sm shadow-elev-1 placeholder:text-subtle"
          />
          {search.what && (
            <Btn
              variant="selected"
              onClick={() => set({ what: "" })}
              aria-label={`Showing only ${countName(search.what as keyof MapCounts)}. Show everything`}
              className="h-10 rounded-sm font-mono text-data"
            >
              {countName(search.what as keyof MapCounts)} ×
            </Btn>
          )}
          <Filter label="rule" value={search.rule} options={RULES} onChange={(v) => set({ rule: v })} />
          <Filter
            label="level"
            value={search.level}
            options={LEVELS.map((l) => [l, l] as const)}
            onChange={(v) => set({ level: v })}
          />
          <Filter
            label="party"
            value={search.party}
            options={parties.map((p) => [p, p] as const)}
            onChange={(v) => set({ party: v })}
          />
          <Btn variant="secondary" onClick={() => exportRecord(whole ? "all" : day)}>
            <Glyph name="icons/export" size={20} />
            Export for auditor
          </Btn>
        </div>
      </div>

      {/* what to review, before any filtering */}
      <section aria-labelledby="review-title">
        <Card className="@container flex flex-col gap-4 p-5">
          <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
            <SectionTitle id="review-title" icon="icons/rules">
              Rules breached
            </SectionTitle>
            <p className="text-body-sm text-subtle">
              {breached} to review {scopeName}
              {waiting > 0 && (
                <>
                  {" · "}
                  <span className="font-semibold text-flag">
                    {waiting} still {waiting === 1 ? "needs" : "need"} the owner
                  </span>
                </>
              )}
            </p>
          </div>
          {breaches.length === 0 ? (
            <p className="flex items-center gap-2 text-body-sm text-subtle">
              <Glyph name="verdicts/clear" size={20} />
              No rule was breached {scopeName}.
            </p>
          ) : (
            <ul className="grid gap-3 @2xl:grid-cols-2 @5xl:grid-cols-3">
              {breaches.map(({ flag, items }) => (
                <li
                  key={flag.rule}
                  className="flex min-w-0 flex-col overflow-hidden rounded-lg border border-flag-border"
                >
                  <div className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3 bg-flag-bg px-3 py-2.5">
                    <Glyph name={flag.glyph} size={28} />
                    <div className="flex min-w-0 flex-col">
                      <h3 className="truncate text-body font-semibold text-ink">{flag.label}</h3>
                      <p className="truncate font-mono text-data text-flag">rule · {flag.logRule}</p>
                    </div>
                    <p className="font-mono text-title font-semibold text-flag">×{items.length}</p>
                  </div>
                  <ol className="flex flex-col">
                    {items.map((f) => {
                      const done = isResolved(f, fine);
                      const on = f.n === search.event && f.day === openDay;
                      return (
                        <li key={f.key} className="border-t border-divider">
                          <button
                            type="button"
                            aria-pressed={on}
                            onClick={() => review(f.n, f.day)}
                            className={cn(
                              "grid w-full grid-cols-[auto_minmax(0,1fr)_auto] items-baseline gap-x-3 px-3 py-2 text-left hover:bg-inset",
                              on && "bg-inset shadow-[inset_3px_0_0_var(--ink)]",
                            )}
                          >
                            <span className="font-mono text-data text-subtle">
                              {whole && `${f.day === TODAY ? "Today" : (DAYS[f.day]?.short ?? "")} `}
                              {f.time}
                            </span>
                            <span className="truncate text-body-sm text-ink">{f.summary}</span>
                            <span
                              className={cn(
                                "text-caption whitespace-nowrap",
                                done ? "text-subtle" : "font-semibold text-flag",
                              )}
                            >
                              {done ? "Resolved" : "To review"}
                            </span>
                          </button>
                        </li>
                      );
                    })}
                  </ol>
                </li>
              ))}
            </ul>
          )}
          {judged > 0 && (
            <div className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3 border-t border-divider pt-3">
              <Glyph name="verdicts/needs-a-look" size={24} />
              <p className="text-body-sm text-copy">
                <span className="font-semibold text-ink">{judged} judged by the model</span> {scopeName}.
                Not a breach, but worth a look.
              </p>
              <Btn
                variant={search.rule === "judged" ? "selected" : "quiet"}
                aria-pressed={search.rule === "judged"}
                onClick={() => set({ rule: search.rule === "judged" ? "" : "judged" })}
              >
                {search.rule === "judged" ? "Showing them" : "Show them"}
              </Btn>
            </div>
          )}
        </Card>
      </section>

      <Card className="@container overflow-clip">
        <div className="sticky top-16 z-10 rounded-t-xl bg-surface">
          <LogHead />
        </div>
        {shown.map((e, i) => (
          <Fragment key={rowId(e)}>
            {whole && e.day !== shown[i - 1]?.day && (
              <p className="border-b border-line bg-inset px-4 py-2 text-caption font-semibold text-ink">
                {DAYS[e.day]?.label}
                {e.day === TODAY && " · today"}
              </p>
            )}
            <LogRow
              event={e}
              selected={e.n === search.event && e.day === openDay}
              onSelect={select}
            />
          </Fragment>
        ))}
        {shown.length < rows.length && (
          <div className="flex items-center gap-3 border-b border-divider px-4 py-3">
            <Btn
              variant="secondary"
              onClick={() => setMore({ key: scopeKey, n: shown.length + PAGE })}
            >
              Show {Math.min(PAGE, rows.length - shown.length).toLocaleString("en-GB")} more
            </Btn>
            <p className="font-mono text-data text-subtle">
              {shown.length.toLocaleString("en-GB")} of {rows.length.toLocaleString("en-GB")} shown
            </p>
          </div>
        )}
        {rows.length === 0 && (
          <div className="flex items-center gap-3 px-4 py-8">
            <Glyph name="verdicts/not-checked" size={24} />
            <p className="text-body-sm text-subtle">Nothing in the record matches these filters.</p>
            <Btn
              variant="quiet"
              onClick={() => set({ what: "", rule: "", level: "", party: "", q: "" })}
            >
              Clear filters
            </Btn>
          </div>
        )}
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
          <ChainFooter state={chain} total={record.length} />
          <p className="font-mono text-data text-subtle">
            {filtered
              ? `showing ${rows.length.toLocaleString("en-GB")} of ${record.length.toLocaleString("en-GB")}`
              : whole
                ? `${DAYS[0]?.label} → today`
                : `${DAYS[day]?.label} · 06:30 → ${record[record.length - 1]?.time.slice(0, 5) ?? ""}`}
          </p>
        </div>
      </Card>

      {selected && (
        <EventDrawer
          event={selected}
          trace={traceOpen}
          onTrace={(open) => setTraceFor(open ? rowId(selected) : null)}
          onClose={() => set({ event: 0, on: "" })}
          onOpen={select}
        />
      )}
    </div>
  );
}

function EventDrawer({
  event: e,
  trace,
  onTrace,
  onClose,
  onOpen,
}: {
  event: CanopyEvent;
  /** The flag's trace, open inside this panel. */
  trace: boolean;
  onTrace: (open: boolean) => void;
  onClose: () => void;
  onOpen: (n: number, day: number) => void;
}) {
  const flag = e.rule ? flagForRule(e.rule) : null;
  const today = e.day === TODAY;
  const raw = {
    date: DAYS[e.day]?.date,
    n: e.n,
    time: e.time,
    by: e.by,
    kind: e.kind,
    summary: e.summary,
    origin: e.origin,
    party: e.party,
    level: e.level,
    rule: e.rule,
    judged: e.judged,
    links: e.links,
    data: e.data,
    prev: e.prev,
    hash: e.hash,
  };
  return (
    <aside
      key={rowId(e)}
      aria-label={`Event ${e.n}`}
      className={cn(
        "rise-in fixed top-16 right-0 bottom-0 z-30 flex w-full flex-col gap-5 overflow-y-auto border-l border-line bg-surface p-6 shadow-elev-3 transition-[max-width] duration-300 ease-out",
        trace ? "max-w-[620px]" : "max-w-[460px]",
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 flex-col gap-1">
          <p className="font-mono text-data text-subtle">
            {!today && `${DAYS[e.day]?.label} · `}#{e.n.toLocaleString("en-GB")} · {e.time} · {e.by} ·{" "}
            {e.kind}
          </p>
          <h2 className="text-title font-semibold text-ink">{e.summary}</h2>
        </div>
        <Btn variant="secondary" icon aria-label="Close" onClick={onClose} className="text-h4 font-light">
          ×
        </Btn>
      </div>

      {flag && (
        <div className="flex flex-col gap-3 rounded-lg border border-flag-border bg-flag-bg p-4">
          <p className="flex items-center gap-2 text-body-sm font-semibold text-flag">
            <Glyph name={flag.glyph} size={20} />
            {flag.label} · <span className="font-mono text-data font-normal">{flag.logRule}</span>
          </p>
          {today ? (
            <>
              <p className="text-body-sm text-copy">{flag.why}</p>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
                <Btn
                  variant={trace ? "selected" : "primary"}
                  aria-expanded={trace}
                  onClick={() => onTrace(!trace)}
                >
                  <Glyph name="icons/zoom" size={20} />
                  {trace ? "Hide the trace" : "Open in trace"}
                </Btn>
                <Link
                  to="/trace/$flagId"
                  params={{ flagId: flag.id }}
                  className="text-caption font-semibold text-subtle hover:text-ink"
                >
                  Full screen →
                </Link>
              </div>
              <div
                className={cn(
                  "grid transition-[grid-template-rows] duration-300 ease-out",
                  trace ? "grid-rows-[1fr]" : "grid-rows-[0fr]",
                )}
              >
                <div className="min-h-0 overflow-hidden" inert={!trace}>
                  <div className="h-[260px] pt-1">
                    {trace && (
                      <TraceCanvas
                        variant="mini"
                        focus={{ kind: "flag", id: flag.id }}
                        onFocus={() => {}}
                        className="h-full"
                      />
                    )}
                  </div>
                </div>
              </div>
            </>
          ) : (
            <p className="text-body-sm text-copy">
              Flagged on {DAYS[e.day]?.label} and resolved that day.
            </p>
          )}
        </div>
      )}

      <dl className="grid grid-cols-[112px_minmax(0,1fr)] gap-x-4 gap-y-2 text-body-sm">
        <dt className="text-subtle">Input origin</dt>
        <dd className="text-ink">{e.origin ?? (e.links.length ? "follows a recorded event" : "none on record")}</dd>
        <dt className="text-subtle">Party</dt>
        <dd className="text-ink">{e.party ?? "inside the café"}</dd>
        <dt className="text-subtle">Information</dt>
        <dd className={cn("capitalize", e.level === "confidential" ? "font-semibold text-conf" : "text-ink")}>
          {e.level}
        </dd>
        <dt className="text-subtle">Links</dt>
        <dd className="flex flex-wrap items-center gap-2 text-ink">
          {e.judged ? (
            <>
              <JudgedTag /> <span className="text-copy">a model judged at least one link</span>
            </>
          ) : (
            "all recorded, none judged"
          )}
        </dd>
        <dt className="text-subtle">Chain</dt>
        <dd className="font-mono text-data text-ink">
          {short(e.prev)} → {short(e.hash)}
        </dd>
      </dl>

      <div className="flex flex-col gap-2">
        <Overline>{e.judged ? "Events the judgement rests on" : "Events it links to"}</Overline>
        {e.links.length === 0 && (
          <p className={cn("text-body-sm", e.rule === "no-input" ? "text-flag" : "text-subtle")}>
            {e.rule === "no-input" ? "No input found. Nothing in the record leads to this." : "This is where the path starts."}
          </p>
        )}
        {e.links.map((n) => {
          const l = byNumber(n, e.day);
          return l ? (
            <button
              key={n}
              type="button"
              onClick={() => {
                onOpen(n, e.day);
                document.getElementById(rowId({ day: e.day, n }))?.scrollIntoView({ block: "center", behavior: "smooth" });
              }}
              className="flex items-baseline gap-3 rounded-sm border border-line px-3 py-2 text-left transition-shadow hover:shadow-elev-1"
            >
              <span className="font-mono text-data text-subtle">
                #{n} · {l.time}
              </span>
              <span className="truncate text-body-sm text-ink">{l.summary}</span>
            </button>
          ) : null;
        })}
      </div>

      <div className="flex flex-col gap-2">
        <Overline>Raw event</Overline>
        <pre className="overflow-x-auto rounded-lg bg-inset p-4 font-mono text-data leading-5 text-copy shadow-well">
          {JSON.stringify(raw, null, 2)}
        </pre>
      </div>
    </aside>
  );
}
