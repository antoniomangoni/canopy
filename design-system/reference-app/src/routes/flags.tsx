import { createFileRoute, Link } from "@tanstack/react-router";

import { FlagActions, FlagChips, FlagMeta } from "@/components/canopy/FlagCard";
import { Glyph } from "@/components/canopy/Glyph";
import { SHELL } from "@/components/canopy/Header";
import { TraceCanvas } from "@/components/canopy/TraceCanvas";
import { Card, Overline } from "@/components/canopy/ui";
import { FLAGS, isFlagId, type FlagId } from "@/lib/canopy/flags";
import { useFine } from "@/lib/canopy/store";
import { cn } from "@/lib/utils";

interface FlagsSearch {
  tab?: string;
  flag?: string;
  type?: string;
}
// Empty values stay out of the address.
function clean(v: Required<FlagsSearch>): FlagsSearch {
  const out: FlagsSearch = {};
  if (v.tab && v.tab !== "open") out.tab = v.tab;
  if (v.flag) out.flag = v.flag;
  if (v.type) out.type = v.type;
  return out;
}
const text = (v: unknown) => (typeof v === "string" ? v : "");

export const Route = createFileRoute("/flags")({
  validateSearch: (raw: Record<string, unknown>): FlagsSearch =>
    clean({ tab: text(raw["tab"]), flag: text(raw["flag"]), type: text(raw["type"]) }),
  head: () => ({
    meta: [
      { title: "Flags · Canopy" },
      {
        name: "description",
        content: "Everything at the café that needs a look, with the trace behind each one.",
      },
      { property: "og:title", content: "Flags · Canopy" },
      {
        property: "og:description",
        content: "Everything at the café that needs a look, with the trace behind each one.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: FlagsInbox,
});

const TABS = [
  ["open", "Open"],
  ["fine", "Resolved"],
  ["all", "All"],
] as const;

function FlagsInbox() {
  const found = Route.useSearch();
  const search = { tab: found.tab ?? "open", flag: found.flag ?? "", type: found.type ?? "" };
  const fine = useFine();
  const tab = TABS.some(([id]) => id === search.tab) ? search.tab : "open";
  const types = search.type.split(",").filter(isFlagId);
  const inTab = (t: string) =>
    FLAGS.filter((f) => (t === "open" ? !fine[f.id] : t === "fine" ? !!fine[f.id] : true));
  const list = inTab(tab).filter((f) => types.length === 0 || types.includes(f.id));
  const toggle = (id: FlagId) =>
    (types.includes(id) ? types.filter((t) => t !== id) : [...types, id]).join(",");

  return (
    <div className={cn(SHELL, "flex flex-col gap-6 pt-6 pb-16")}>
      <div className="flex flex-col gap-2">
        <h1 className="text-h2 font-light text-ink">Flags</h1>
        <p className="max-w-[640px] text-body text-copy">
          Everything that needs a look. Open one to see its path, or mark it as resolved.
        </p>
      </div>

      <section aria-label="Flag list" className="flex flex-col gap-4">
        <div role="tablist" aria-label="Flags" className="flex gap-6 border-b border-line">
          {TABS.map(([id, label]) => (
            <Link
              key={id}
              to="/flags"
              search={clean({ ...search, tab: id, flag: "" })}
              role="tab"
              aria-selected={tab === id}
              className={cn(
                "relative flex h-10 items-center gap-2 text-body-sm font-semibold text-subtle hover:text-ink",
                tab === id &&
                  "text-ink after:absolute after:inset-x-0 after:-bottom-px after:h-0.5 after:rounded-full after:bg-ink",
              )}
            >
              {label}
              <span className="font-mono text-data-sm text-subtle">{inTab(id).length}</span>
            </Link>
          ))}
        </div>

        <div
          className="flex flex-wrap items-center gap-2"
          role="group"
          aria-label="Filter by kind of flag"
        >
          {FLAGS.slice()
            .reverse()
            .map((f) => {
              const on = types.includes(f.id);
              return (
                <Link
                  key={f.id}
                  to="/flags"
                  search={clean({ ...search, type: toggle(f.id), flag: "" })}
                  aria-pressed={on}
                  className={cn(
                    "inline-flex h-7 items-center gap-1 rounded-full border pr-3 pl-2 text-chip font-semibold transition-[box-shadow,background-color] duration-150",
                    on
                      ? "border-flag-border bg-flag-bg text-flag shadow-well"
                      : "border-line-strong bg-surface text-subtle shadow-elev-1 hover:text-ink",
                  )}
                >
                  <Glyph name={f.glyph} size={18} className={on ? "" : "opacity-70"} />
                  {f.label}
                </Link>
              );
            })}
        </div>

        <ul className="flex flex-col gap-3">
          {list.map((f) => {
            const on = search.flag === f.id;
            return (
              <li key={f.id}>
                <Card
                  className={cn(
                    "overflow-hidden transition-[box-shadow,border-color] duration-200 ease-out",
                    on ? "border-ink shadow-elev-2" : "hover:shadow-elev-2",
                  )}
                >
                  <Link
                    to="/flags"
                    search={clean({ ...search, flag: on ? "" : f.id })}
                    resetScroll={false}
                    replace
                    aria-expanded={on}
                    className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 p-4 md:px-6"
                  >
                    <span className="flex min-w-0 flex-col gap-2">
                      <span className="flex flex-wrap items-center gap-x-3 gap-y-2">
                        <FlagChips flag={f} />
                        <span className="text-caption text-subtle">{f.meta}</span>
                      </span>
                      <span className="text-title font-semibold text-ink">{f.title}</span>
                    </span>
                    <span
                      aria-hidden="true"
                      className={cn(
                        "flex size-8 items-center justify-center rounded-full text-h4 text-ghost transition-transform duration-200",
                        on && "rotate-90 text-ink",
                      )}
                    >
                      ›
                    </span>
                  </Link>
                  <div
                    className={cn(
                      "grid transition-[grid-template-rows] duration-300 ease-out",
                      on ? "grid-rows-[1fr]" : "grid-rows-[0fr]",
                    )}
                  >
                    <div className="min-h-0 overflow-hidden" inert={!on}>
                      <div className="grid gap-6 border-t border-divider p-4 md:p-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
                        <div className="flex flex-col gap-4">
                          <p className="text-body text-copy">{f.body}</p>
                          <div className="flex flex-col gap-1 rounded-lg bg-inset p-4 shadow-well">
                            <p className="text-body-sm font-semibold text-ink">
                              Why this was flagged
                            </p>
                            <p className="text-body-sm text-copy">{f.why}</p>
                          </div>
                          <FlagMeta flag={f} />
                          <FlagActions flag={f} />
                        </div>
                        <div className="flex flex-col gap-2">
                          <Overline>The path</Overline>
                          <div className="h-[280px]">
                            {on && (
                              <TraceCanvas
                                variant="mini"
                                focus={{ kind: "flag", id: f.id }}
                                onFocus={() => {}}
                                className="h-full"
                              />
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </Card>
              </li>
            );
          })}
        </ul>

        {list.length === 0 && (
          <Card className="flex items-center gap-3 p-6">
            <Glyph name="verdicts/clear" size={28} />
            <p className="text-body text-ink">
              No flags in {TABS.find(([id]) => id === tab)?.[1] ?? "Open"}.
            </p>
          </Card>
        )}
      </section>
    </div>
  );
}
