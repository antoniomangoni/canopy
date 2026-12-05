import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { Reveal, Stat, TrendChart, type TrendPoint } from "@/components/canopy/Dashboard";
import { Glyph } from "@/components/canopy/Glyph";
import { SHELL } from "@/components/canopy/Header";
import { TraceCanvas, type Focus } from "@/components/canopy/TraceCanvas";
import { Btn, Card, SectionTitle, Tip } from "@/components/canopy/ui";
import { FLAGS, type FlagId } from "@/lib/canopy/flags";
import { DAYS, TODAY } from "@/lib/canopy/record";
import { getRepeats, repeatFlag, repeatWhat, type Repeat } from "@/lib/canopy/repeats";
import { isResolved, useFine } from "@/lib/canopy/store";
import { getWeek, summariseWeek } from "@/lib/canopy/week";
import { cn } from "@/lib/utils";

const DESCRIPTION =
  "The week at the café at a glance: what was flagged each day, what was resolved, and the issues that keep recurring.";

export const Route = createFileRoute("/week")({
  head: () => ({
    meta: [
      { title: "This week at the café · Canopy" },
      { name: "description", content: DESCRIPTION },
      { property: "og:title", content: "This week at the café · Canopy" },
      { property: "og:description", content: DESCRIPTION },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  validateSearch: (search: Record<string, unknown>): { issue?: string } => {
    const issue = search["issue"];
    return typeof issue === "string" && issue ? { issue } : {};
  },
  component: Week,
});

function RecurringCard({ repeat: r, onShow }: { repeat: Repeat; onShow: (id: FlagId) => void }) {
  const fine = useFine();
  const flag = repeatFlag(r);
  const n = r.occurrences.length;
  const resolved = r.occurrences.filter((o) => isResolved(o, fine)).length;
  const onMap = r.occurrences.find((o) => o.flagId)?.flagId ?? null;
  return (
    <Card className="flex flex-col gap-4 border-flag-border p-4 shadow-none">
      <div className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-x-3">
        {flag ? <Glyph name={flag.glyph} size={32} /> : <span />}
        <div className="flex min-w-0 flex-col">
          <h3 className="text-body font-semibold text-ink">{repeatWhat(r)}</h3>
          <p className="text-caption text-subtle">
            {flag?.label} · {r.by}
          </p>
        </div>
        <p className="flex shrink-0 items-baseline gap-1.5 rounded-full border border-flag-border bg-flag-bg px-3 py-1 text-flag">
          <span className="font-mono text-title font-semibold">×{n}</span>
          <span className="text-caption font-semibold">this week</span>
        </p>
      </div>

      {/* the week as a line: a mark on every day it happened */}
      <ol
        className="relative grid"
        style={{ gridTemplateColumns: `repeat(${DAYS.length}, minmax(0, 1fr))` }}
      >
        {/* the same dotted line the trace is drawn with */}
        <li
          aria-hidden="true"
          className="pointer-events-none absolute top-[12px] h-1"
          style={{ left: `${50 / DAYS.length}%`, right: `${50 / DAYS.length}%` }}
        >
          <svg width="100%" height="4" className="block overflow-visible">
            <line
              x1="0"
              x2="100%"
              y1="2"
              y2="2"
              stroke="var(--edge)"
              strokeWidth={1.8}
              strokeDasharray="0.1 5"
              strokeLinecap="round"
            />
          </svg>
        </li>
        {DAYS.map((d, i) => {
          const hits = r.occurrences.filter((o) => o.day === i);
          return (
            <li key={d.key} className="relative flex flex-col items-center gap-1">
              {hits.length === 0 ? (
                <>
                  <span className="relative flex h-7 items-center">
                    <span
                      className={cn(
                        "h-2 w-2 rounded-full",
                        "ring-4 ring-surface",
                        i > TODAY ? "border border-line-strong bg-surface" : "bg-edge",
                      )}
                    />
                  </span>
                  <span className="font-mono text-data-xs text-subtle">{d.short}</span>
                </>
              ) : (
                hits.map((o) => {
                  const done = isResolved(o, fine);
                  return (
                    <Link
                      key={o.key}
                      to="/log"
                      search={{ ...(o.day === TODAY ? {} : { day: d.key }), event: o.n }}
                      title={o.summary}
                      aria-label={`${o.day === TODAY ? "Today" : d.label}, ${o.time}: ${done ? "resolved" : "needs you"}. Open it in the record`}
                      className="group relative flex flex-col items-center gap-1 rounded-md px-1 pb-1"
                    >
                      <span
                        className={cn(
                          "flex h-7 w-7 items-center justify-center rounded-full border ring-4 ring-surface transition-transform duration-150 group-hover:scale-110",
                          done
                            ? "border-line-strong bg-surface shadow-elev-1"
                            : "border-flag bg-flag shadow-halo-flag",
                        )}
                      >
                        {done && <Glyph name="icons/tick" size={18} />}
                      </span>
                      <span className="font-mono text-data-xs font-semibold text-ink">
                        {o.day === TODAY ? "Today" : d.short}
                      </span>
                      <span className="font-mono text-data-xs text-subtle">{o.time}</span>
                      <span
                        className={cn(
                          "text-center text-caption",
                          done ? "text-subtle" : "font-semibold text-flag",
                        )}
                      >
                        {done ? "Resolved" : "Needs you"}
                      </span>
                    </Link>
                  );
                })
              )}
            </li>
          );
        })}
      </ol>

      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-t border-divider pt-3">
        <p className="text-body-sm text-subtle">
          {n} times · {resolved} resolved
          {n - resolved > 0 && (
            <>
              {" · "}
              <span className="font-semibold text-flag">
                {n - resolved} {n - resolved === 1 ? "needs" : "need"} you
              </span>
            </>
          )}
        </p>
        {onMap && (
          <Btn variant="secondary" onClick={() => onShow(onMap)}>
            <Glyph name="icons/zoom" size={20} />
            Show on the map
          </Btn>
        )}
      </div>
    </Card>
  );
}

const COLS =
  "grid grid-cols-[minmax(0,1fr)_4.5rem_4.5rem] sm:grid-cols-[minmax(0,1fr)_6rem_6rem_10rem] items-center gap-x-3 px-3";

function Week() {
  const [focus, setFocus] = useState<Focus>({ kind: "all" });
  const fine = useFine();
  const { issue } = Route.useSearch();
  const navigate = Route.useNavigate();
  const repeats = getRepeats();
  const shown = repeats.find((r) => r.key === issue) ?? repeats[0];
  // a recurring issue stays on the map even when today's occurrence was resolved
  const hidden = FLAGS.filter(
    (f) => fine[f.id] && !repeats.some((r) => r.rule === f.rule && r.by === f.by),
  ).map((f) => f.id);
  const showOnMap = (id: FlagId) => {
    setFocus({ kind: "flag", id });
    document.getElementById("week-map")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };
  const days = getWeek();
  const sum = summariseWeek();
  const open = FLAGS.filter((f) => !fine[f.id]);
  const resolvedToday = FLAGS.length - open.length;
  const resolved = sum.ticked + resolvedToday;
  const points: TrendPoint[] = days.map((d) => {
    const done = d.today ? resolvedToday : d.ticked;
    return {
      key: d.key,
      label: d.today ? "Today" : d.short,
      flagged: d.upcoming ? null : d.flags,
      resolved: done,
      strong: d.today,
      aria: d.upcoming
        ? `${d.label}: not yet.`
        : `${d.label}${d.today ? ", today" : ""}: ${d.flags} flagged, ${done} resolved.`,
    };
  });

  return (
    <div className={cn(SHELL, "flex flex-col gap-6 pt-4 pb-16")}>
      {/* the week in numbers */}
      <Card className="flex flex-col gap-5 p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h1 className="text-h3 font-semibold text-ink">This week at the café</h1>
          <p className="font-mono text-data text-subtle">
            {days[0]?.label} to today, {days[TODAY]?.label}
          </p>
        </div>

        <dl className="grid grid-cols-3 gap-3">
          <Stat value={sum.flags} label="Flagged" icon="icons/alerts" />
          <Stat value={resolved} label="Resolved" icon="icons/tick" />
          <Stat value={open.length} label="Needs you" icon="icons/inbox" alert={open.length > 0} />
        </dl>

        <TrendChart
          points={points}
          wrap={(p, className, children) =>
            p.strong ? (
              <Link to="/" aria-label={`${p.aria} Open Today`} className={className}>
                {children}
              </Link>
            ) : (
              <Link
                to="/log"
                search={{ day: p.key }}
                aria-label={`${p.aria} Open that day's record`}
                className={className}
              >
                {children}
              </Link>
            )
          }
        />

        <Reveal label="Day by day">
          <div
            className={cn(COLS, "label-overline border-b border-divider pb-2")}
            aria-hidden="true"
          >
            <span>Date</span>
            <span className="text-right">Flagged</span>
            <span className="text-right">Resolved</span>
            <span className="max-sm:hidden">Status</span>
          </div>
          <ol className="flex flex-col">
            {days.map((d) => {
              const done = d.today ? resolvedToday : d.ticked;
              const left = d.flags - done;
              const status = d.upcoming
                ? "Not yet"
                : d.flags === 0
                  ? "Clear"
                  : left > 0
                    ? `${left} ${left === 1 ? "needs" : "need"} you`
                    : "Resolved";
              const row = cn(COLS, "h-11 border-b border-divider last:border-b-0");
              const cells = (
                <>
                  <span className="flex min-w-0 items-baseline gap-2">
                    <span
                      className={cn(
                        "truncate text-body-sm",
                        d.today ? "font-semibold text-ink" : "text-ink",
                      )}
                    >
                      {d.label}
                    </span>
                    {d.today && <span className="font-mono text-data-xs text-subtle">today</span>}
                  </span>
                  <span
                    className={cn(
                      "text-right font-mono text-body",
                      d.flags > 0 ? "font-semibold text-ink" : "text-subtle",
                    )}
                  >
                    {d.upcoming ? "–" : d.flags}
                  </span>
                  <span
                    className={cn(
                      "text-right font-mono text-body",
                      done > 0 ? "font-semibold text-ink" : "text-subtle",
                    )}
                  >
                    {d.upcoming ? "–" : done}
                  </span>
                  <span
                    className={cn(
                      "text-body-sm max-sm:hidden",
                      left > 0 ? "font-semibold text-flag" : "text-subtle",
                    )}
                  >
                    {status}
                  </span>
                </>
              );
              const label = `${d.label}${d.today ? ", today" : ""}: ${d.flags} flagged, ${done} resolved.`;
              return (
                <li key={d.key}>
                  {d.upcoming ? (
                    <div className={cn(row, "opacity-60")}>{cells}</div>
                  ) : d.today ? (
                    <Link
                      to="/"
                      aria-label={`${label} Open Today`}
                      className={cn(row, "rounded-sm hover:bg-inset")}
                    >
                      {cells}
                    </Link>
                  ) : (
                    <Link
                      to="/log"
                      search={{ day: d.key }}
                      aria-label={`${label} Open that day's record`}
                      className={cn(row, "rounded-sm hover:bg-inset")}
                    >
                      {cells}
                    </Link>
                  )}
                </li>
              );
            })}
          </ol>
        </Reveal>
      </Card>

      {/* the week map, with what keeps coming back beside it in the same card */}
      <Card className="grid xl:grid-cols-[minmax(0,1fr)_24rem]">
        <section
          id="week-map"
          aria-labelledby="week-map-title"
          className="flex min-w-0 scroll-mt-20 flex-col gap-3 p-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 px-3 pt-2">
            <SectionTitle id="week-map-title" icon="icons/map">
              The week map
            </SectionTitle>
            <p className="text-caption text-subtle">
              Click a box to open it day by day · ×3 marks a recurring issue
            </p>
          </div>
          <TraceCanvas
            scope="week"
            focus={focus}
            onFocus={setFocus}
            showJump
            hiddenFlags={hidden}
            className="h-[560px] xl:h-auto xl:min-h-[680px] xl:flex-1"
          />
        </section>

        <section
          aria-labelledby="repeats-title"
          className="flex min-w-0 flex-col gap-3 border-t border-line p-4 xl:border-t-0 xl:border-l"
        >
          {/* the title and the issue buttons share one line */}
          <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 px-1 pt-1">
            <SectionTitle id="repeats-title" icon="icons/alerts">
              Recurring issues
            </SectionTitle>
            {repeats.length > 1 && (
              <div
                role="group"
                aria-label="Which recurring issue to show"
                className="flex flex-wrap gap-2 xl:gap-1.5"
              >
                {repeats.map((r) => {
                  const flag = repeatFlag(r);
                  const on = r.key === shown?.key;
                  const left = r.occurrences.filter((o) => !isResolved(o, fine)).length;
                  return (
                    <Tip key={r.key} label={`${flag?.label} · ${r.by}`}>
                      <button
                        type="button"
                        aria-pressed={on}
                        onClick={() =>
                          void navigate({
                            to: ".",
                            search: { issue: r.key },
                            replace: true,
                            resetScroll: false,
                          })
                        }
                        className={cn(
                          "flex h-9 items-center gap-1.5 rounded-full border pr-3 pl-1.5 text-body-sm xl:gap-1 xl:pr-2.5 xl:pl-1 font-semibold transition-[background-color,box-shadow,transform] duration-150",
                          on
                            ? "border-ink bg-ink text-primary-foreground shadow-elev-1"
                            : "border-line-strong bg-surface text-ink hover:-translate-y-px hover:shadow-elev-2",
                        )}
                      >
                        {flag && (
                          <span className="flex size-6 items-center justify-center rounded-full bg-surface">
                            <Glyph name={flag.glyph} size={20} />
                          </span>
                        )}
                        {/* the side column is narrow: the name stays for screen readers and the tooltip */}
                        <span className="truncate xl:sr-only">
                          {flag?.label} · {r.by}
                        </span>
                        <span
                          className={cn("font-mono text-data", on ? "opacity-80" : "text-subtle")}
                        >
                          ×{r.occurrences.length}
                        </span>
                        {left > 0 && (
                          <span
                            className="size-2 rounded-full bg-coral"
                            aria-label={`${left} need you`}
                          />
                        )}
                      </button>
                    </Tip>
                  );
                })}
              </div>
            )}
          </div>
          {repeats.length === 0 ? (
            <div className="flex flex-col items-start gap-2 rounded-lg border border-line p-5">
              <Glyph name="verdicts/clear" size={32} />
              <p className="text-h4 text-ink">Nothing recurred this week.</p>
            </div>
          ) : (
            <>
              <p className="px-1 text-caption text-subtle">
                {repeats.length} {repeats.length === 1 ? "issue" : "issues"} came back this week.
                {repeats.length > 1 && " Pick one to see its week."}
              </p>
              {shown && <RecurringCard key={shown.key} repeat={shown} onShow={showOnMap} />}
            </>
          )}
        </section>
      </Card>
    </div>
  );
}
