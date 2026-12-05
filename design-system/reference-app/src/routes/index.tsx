import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { Reveal, Stat, TrendChart, type TrendPoint } from "@/components/canopy/Dashboard";
import { FlagCard } from "@/components/canopy/FlagCard";
import { Glyph } from "@/components/canopy/Glyph";
import { SHELL } from "@/components/canopy/Header";
import { ChainFooter, LogHead, LogRow } from "@/components/canopy/LogRow";
import { TraceCanvas, type Focus } from "@/components/canopy/TraceCanvas";
import { Card, JudgedTag, SectionTitle } from "@/components/canopy/ui";
import { FLAGS, getFlag } from "@/lib/canopy/flags";
import { DAYS, getRecord, summarise, TODAY, verifyChain } from "@/lib/canopy/record";
import { isResolved, useFine } from "@/lib/canopy/store";
import { getDayHours } from "@/lib/canopy/week";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Today at the café · Canopy" },
      {
        name: "description",
        content: "Everything your café's assistants did today, and the few things that need you.",
      },
      { property: "og:title", content: "Today at the café · Canopy" },
      {
        property: "og:description",
        content: "Everything your café's assistants did today, and the few things that need you.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Today,
});

const ROW = "grid grid-cols-[3.5rem_minmax(0,1fr)_auto] items-center gap-x-3 px-3";

function Today() {
  const [focus, setFocus] = useState<Focus>({ kind: "all" });
  const fine = useFine();
  const record = getRecord();
  const sum = summarise(record);
  const open = FLAGS.filter((f) => !fine[f.id]);
  const ticked = FLAGS.length - open.length;
  const hours = getDayHours();
  const raised = hours.flatMap((h) => h.flags);
  const points: TrendPoint[] = hours.map((h) => {
    const done = h.flags.filter((f) => isResolved(f, fine)).length;
    return {
      key: h.label,
      label: h.label,
      flagged: h.flags.length,
      resolved: done,
      aria: `${h.label}: ${h.flags.length} flagged, ${done} resolved.`,
    };
  });
  const last = record.slice(-4).reverse();
  const num = (n: number) => n.toLocaleString("en-GB");
  const showFlag = (id: (typeof FLAGS)[number]["id"]) => {
    setFocus({ kind: "flag", id });
    document.getElementById("cafe-map")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };

  return (
    <div className={cn(SHELL, "flex flex-col gap-6 pt-4 pb-16")}>
      <h1 className="sr-only">Today at the café</h1>

      {/* the day in numbers */}
      <Card className="flex flex-col gap-5 p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <p className="text-h3 font-semibold text-ink">Today at the café</p>
          <p className="flex items-center gap-2 font-mono text-data text-subtle">
            {DAYS[TODAY]?.label}
            <span className="size-1.5 rounded-full bg-edge" />
            updated 2 min ago
          </p>
        </div>

        <dl className="grid grid-cols-3 gap-3">
          <Stat value={raised.length} label="Flagged" icon="icons/alerts" />
          <Stat value={ticked} label="Resolved" icon="icons/tick" />
          <Stat value={open.length} label="Needs you" icon="icons/inbox" alert={open.length > 0} />
        </dl>

        <TrendChart points={points} />

        <Reveal label="Each flag, by time">
          <div
            className={cn(ROW, "label-overline border-b border-divider pb-2")}
            aria-hidden="true"
          >
            <span>Time</span>
            <span>Flagged</span>
            <span className="text-right">Status</span>
          </div>
          {raised.length === 0 ? (
            <p className="flex items-center gap-2 px-3 pt-3 text-body-sm text-subtle">
              <Glyph name="verdicts/clear" size={20} />
              Nothing flagged today.
            </p>
          ) : (
            <ol className="flex flex-col">
              {raised.map((f) => {
                const done = isResolved(f, fine);
                const title = f.flagId ? getFlag(f.flagId).title : f.summary;
                const cells = (
                  <>
                    <span className="font-mono text-body-sm text-subtle">{f.time}</span>
                    <span className="truncate text-body-sm text-ink">{title}</span>
                    <span
                      className={cn(
                        "text-right text-body-sm whitespace-nowrap",
                        done ? "text-subtle" : "font-semibold text-flag",
                      )}
                    >
                      {done ? "Resolved" : "Needs you"}
                    </span>
                  </>
                );
                const row = cn(ROW, "h-11 w-full border-b border-divider text-left");
                const id = f.flagId;
                return (
                  <li key={f.key} className="last:[&>*]:border-b-0">
                    {id ? (
                      <button
                        type="button"
                        onClick={() => showFlag(id)}
                        aria-label={`${f.time}, ${title}: ${done ? "resolved" : "needs you"}. Show on the map`}
                        className={cn(row, "rounded-sm hover:bg-inset")}
                      >
                        {cells}
                      </button>
                    ) : (
                      <div className={row}>{cells}</div>
                    )}
                  </li>
                );
              })}
            </ol>
          )}
        </Reveal>
      </Card>

      {/* the café map, with what needs you beside it in the same card */}
      <Card className="grid xl:grid-cols-[minmax(0,1fr)_24rem]">
        <section
          id="cafe-map"
          aria-labelledby="map-title"
          className="flex min-w-0 scroll-mt-20 flex-col gap-3 p-3"
        >
          <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 px-3 pt-2">
            <SectionTitle id="map-title" icon="icons/map">
              The café map
            </SectionTitle>
            <p className="text-caption text-subtle">
              Scroll to zoom in · drag to move · click a box to open its branch
            </p>
          </div>
          <TraceCanvas
            focus={focus}
            onFocus={setFocus}
            showJump
            hiddenFlags={FLAGS.filter((f) => fine[f.id]).map((f) => f.id)}
            className="h-[560px] xl:h-auto xl:min-h-[680px] xl:flex-1"
          />
        </section>

        <section
          aria-labelledby="needs-title"
          className="flex min-w-0 flex-col gap-3 border-t border-line p-4 xl:border-t-0 xl:border-l"
        >
          <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-1 pt-1">
            <SectionTitle id="needs-title" icon="icons/inbox">
              Needs you
              {open.length > 0 && (
                <span className="ml-2 inline-flex h-6 min-w-6 items-center justify-center rounded-full border border-flag-border bg-flag-bg px-2 align-middle font-mono text-data font-semibold text-flag">
                  {open.length}
                </span>
              )}
            </SectionTitle>
            <Link to="/flags" className="text-caption font-semibold text-subtle hover:text-ink">
              All flags →
            </Link>
          </div>
          {open.length > 0 && (
            <p className="px-1 text-caption text-subtle">Pick one to follow its path on the map.</p>
          )}
          {open.map((f) => (
            <FlagCard
              key={f.id}
              flag={f}
              active={focus.kind === "flag" && focus.id === f.id}
              onShow={() => showFlag(f.id)}
              className="p-4 shadow-none"
            />
          ))}
          {open.length === 0 && (
            <div className="flex flex-col items-start gap-2 rounded-lg border border-line p-5">
              <Glyph name="verdicts/clear" size={32} />
              <p className="text-h4 text-ink">Nothing needs you.</p>
              <p className="text-body-sm text-subtle">{num(sum.total)} actions, all traced.</p>
            </div>
          )}
          <button
            type="button"
            onClick={() => {
              setFocus({ kind: "group", id: "ord-refunds" });
              document
                .getElementById("cafe-map")
                ?.scrollIntoView({ behavior: "smooth", block: "nearest" });
            }}
            className="flex items-center gap-3 rounded-lg border border-line bg-look-bg px-4 py-3 text-left transition-shadow duration-150 hover:shadow-elev-1"
          >
            <Glyph name="verdicts/needs-a-look" size={24} />
            <span className="min-w-0 flex-1">
              <span className="block text-body-sm font-semibold text-ink">
                {sum.toLookAt} refunds went over your €40 limit
              </span>
              <span className="block text-caption text-subtle">
                Worth a look when you have a minute
              </span>
            </span>
            <JudgedTag />
          </button>
        </section>
      </Card>

      {/* the record */}
      <section aria-labelledby="record-title">
        <Card className="@container overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 px-5 pt-4 pb-2">
            <SectionTitle id="record-title" icon="icons/log">
              The record
              <span className="ml-2 text-caption font-normal text-subtle">last 4 events</span>
            </SectionTitle>
            <Link to="/log" className="text-body-sm font-semibold text-ink hover:underline">
              See the whole log →
            </Link>
          </div>
          <LogHead chain={false} />
          {last.map((e) => (
            <LogRow key={e.n} event={e} chain={false} />
          ))}
          <ChainFooter state={verifyChain(record)} total={sum.total} className="px-4 py-3" />
        </Card>
      </section>
    </div>
  );
}
