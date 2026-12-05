import { createFileRoute, Link, notFound } from "@tanstack/react-router";
import { useState } from "react";
import { toast } from "sonner";

import { FlagChips, FlagMeta, tickFlag } from "@/components/canopy/FlagCard";
import { Glyph } from "@/components/canopy/Glyph";
import { SHELL } from "@/components/canopy/Header";
import { TraceCanvas, type Focus } from "@/components/canopy/TraceCanvas";
import { Btn, btn, Card, SectionTitle, Tip } from "@/components/canopy/ui";
import { getFlag, isFlagId, type Flag } from "@/lib/canopy/flags";
import { byTag, short } from "@/lib/canopy/record";
import { reopen, useFine, useRole, useWalked, walkBack } from "@/lib/canopy/store";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/trace/$flagId")({
  loader: ({ params }) => {
    if (!isFlagId(params.flagId)) throw notFound();
    return { flagId: params.flagId, title: getFlag(params.flagId).title };
  },
  head: ({ loaderData }) => {
    const title = loaderData ? `${loaderData.title} · Canopy` : "Trace · Canopy";
    const description = "The trace behind this flag: what came in, who acted, and why Canopy flagged it.";
    return {
      meta: [
        { title },
        { name: "description", content: description },
        { property: "og:title", content: title },
        { property: "og:description", content: description },
        { property: "og:type", content: "website" },
        { name: "twitter:card", content: "summary_large_image" },
        ...(loaderData ? [] : [{ name: "robots", content: "noindex" }]),
      ],
    };
  },
  component: TracePage,
  notFoundComponent: () => (
    <div className={cn(SHELL, "py-16")}>
      <Card className="max-w-xl p-6">
        <p className="text-h4 text-ink">We can't find that flag.</p>
        <p className="mt-2 text-body-sm text-subtle">It may have been opened from an old link.</p>
        <Link to="/flags" className={cn(btn({ variant: "secondary" }), "mt-4")}>
          See all flags
        </Link>
      </Card>
    </div>
  ),
  errorComponent: () => (
    <div className={cn(SHELL, "py-16")}>
      <Card className="max-w-xl p-6">
        <p className="text-h4 text-ink">We can't reach your record right now.</p>
        <p className="mt-2 text-body-sm text-subtle">Nothing has been lost. We'll keep trying.</p>
      </Card>
    </div>
  ),
});

function TracePage() {
  const { flagId } = Route.useLoaderData();
  return <TraceDetail key={flagId} flag={getFlag(flagId)} />;
}

function TraceDetail({ flag }: { flag: Flag }) {
  const [focus, setFocus] = useState<Focus>({ kind: "flag", id: flag.id });
  const fine = useFine()[flag.id];
  const walked = useWalked()[flag.id];
  const role = useRole();
  const canWalk = flag.walkBack !== null && !walked;

  return (
    <div className={cn(SHELL, "flex flex-col gap-6 pt-6 pb-16")}>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
        <div className="flex min-w-0 flex-col gap-3">
          <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-body-sm text-subtle">
            <Link to="/" className="font-semibold hover:text-ink">
              Today
            </Link>
            <span className="text-ghost">›</span>
            <span className="truncate">{flag.by}</span>
          </nav>
          <h1 className="text-h3 font-light text-ink md:text-h2">{flag.title}</h1>
          <div className="flex flex-wrap items-center gap-3">
            <FlagChips flag={flag} />
            <span className="text-caption text-subtle">{flag.meta}</span>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Btn variant="selected" aria-current="page">
            <Glyph name="icons/zoom" size={20} />
            See the trace
          </Btn>
          {fine ? (
            <Btn variant="secondary" onClick={() => reopen(flag.id)}>
              Reopen
            </Btn>
          ) : (
            <Btn variant="secondary" onClick={() => tickFlag(flag)}>
              <Glyph name="icons/tick" size={20} />
              Resolve
            </Btn>
          )}
          <Tip
            label={
              walked
                ? "Already walked back"
                : canWalk
                  ? "Undo this action"
                  : "This can't be undone from Canopy."
            }
          >
            <span tabIndex={canWalk ? -1 : 0} className="rounded-full">
              <Btn
                variant="secondary"
                disabled={!canWalk}
                onClick={() => {
                  walkBack(flag.id);
                  toast("Walked back", { description: flag.walkBack ?? "" });
                }}
              >
                <Glyph name="icons/walk-back" size={20} />
                {walked ? "Walked back" : "Walk back"}
              </Btn>
            </span>
          </Tip>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-12">
        <section aria-labelledby="trace-title" className="xl:col-span-8">
          <Card className="flex flex-col gap-3 p-3">
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 px-3 pt-2">
              <SectionTitle id="trace-title" icon="icons/zoom">
                Trace
              </SectionTitle>
              <p className="text-caption text-subtle">
                Only this path is shown · zoom out to see where it sits in the day
              </p>
            </div>
            <TraceCanvas
              focus={focus}
              onFocus={setFocus}
              homeFlag={flag.id}
              className="h-[440px] xl:h-[480px]"
            />
          </Card>
        </section>

        <aside aria-labelledby="what-title" className="xl:col-span-4">
          <Card className="flex flex-col gap-5 p-6">
            <SectionTitle id="what-title">What happened</SectionTitle>
            <ol className="relative flex flex-col">
              <span className="absolute top-3 bottom-3 left-[5px] w-px bg-line-strong" aria-hidden="true" />
              {flag.timeline.map((step, i) => {
                if ("missing" in step)
                  return (
                    <li key={i} className="relative flex gap-3 py-2 pl-0">
                      <span className="relative z-1 mt-1 size-[11px] shrink-0 rounded-full border-[1.5px] border-dotted border-ghost bg-surface" />
                      <span className="min-w-0">
                        <span className="block font-mono text-data text-subtle">{step.time}</span>
                        <span className="block text-body-sm text-subtle italic">{step.missing}</span>
                      </span>
                    </li>
                  );
                const ev = byTag(step.tag);
                if (!ev) return null;
                const hot = ev.rule !== null;
                return (
                  <li key={i} className="relative">
                    <Link
                      to="/log"
                      search={{ event: ev.n }}
                      className={cn(
                        "-mr-2 flex gap-3 rounded-sm py-2 pr-2 transition-colors duration-150",
                        hot ? "bg-flag-bg shadow-[0_0_0_8px_var(--flag-bg)]" : "hover:bg-inset",
                      )}
                    >
                      <span
                        className={cn(
                          "relative z-1 mt-1 size-[11px] shrink-0 rounded-full border-[1.5px]",
                          hot ? "border-flag bg-flag" : "border-edge bg-surface",
                        )}
                      />
                      <span className="min-w-0">
                        <span className="flex flex-wrap gap-x-2 font-mono text-data">
                          <span className="text-ink">{ev.time}</span>
                          <span className={hot ? "text-flag" : "text-subtle"}>{ev.kind}</span>
                        </span>
                        <span className="block text-body-sm text-copy">{ev.summary}</span>
                        {role === "auditor" && (
                          <span className="block font-mono text-data-sm text-subtle">
                            #{ev.n} · {short(ev.prev)} → {short(ev.hash)}
                          </span>
                        )}
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ol>

            <div className="flex flex-col gap-2 rounded-lg bg-inset p-4 shadow-well">
              <p className="text-body-sm font-semibold text-ink">Why this was flagged</p>
              <p className="text-body-sm text-copy">{flag.why}</p>
              <p className="font-mono text-data text-subtle">rule · {flag.rule}</p>
            </div>
            <FlagMeta flag={flag} />
            {fine && (
              <p className="flex items-center gap-2 text-caption text-subtle">
                <Glyph name="icons/tick" size={18} />
                Resolved by {fine.by} at {fine.at}. The record keeps it.
              </p>
            )}
            <Link
              to="/log"
              search={{ event: byTag(flag.eventTag)?.n ?? 0 }}
              className="text-body-sm font-semibold text-ink hover:underline"
            >
              See this as a list in the log →
            </Link>
          </Card>
        </aside>
      </div>
    </div>
  );
}
