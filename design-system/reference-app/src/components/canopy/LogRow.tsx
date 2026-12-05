import { memo } from "react";

import { flagForRule } from "@/lib/canopy/flags";
import { DAYS, short, TODAY, type CanopyEvent } from "@/lib/canopy/record";
import { cn } from "@/lib/utils";

import { Glyph } from "./Glyph";
import { JudgedTag } from "./ui";

export const LOG_COLS_FULL =
  "grid-cols-[56px_76px_minmax(0,1fr)_28px] @4xl:grid-cols-[56px_76px_96px_132px_minmax(0,1fr)_150px_150px_28px]";
export const LOG_COLS_SHORT =
  "grid-cols-[56px_76px_minmax(0,1fr)_28px] @2xl:grid-cols-[56px_76px_96px_132px_minmax(0,1fr)_150px_28px]";

/** Event numbers start again each day, so rows from earlier days carry their day. */
export const rowId = (e: Pick<CanopyEvent, "day" | "n">) =>
  e.day === TODAY ? `ev-${e.n}` : `ev-${DAYS[e.day]?.key ?? e.day}-${e.n}`;

/** One event in the record: # · time · by · kind · what · rule · prev → hash · glyph. */
export const LogRow = memo(function LogRow({
  event: e,
  selected = false,
  chain = true,
  onSelect,
}: {
  event: CanopyEvent;
  selected?: boolean;
  chain?: boolean;
  onSelect?: (n: number, day: number) => void;
}) {
  const flag = e.rule ? flagForRule(e.rule) : null;
  const Tag = onSelect ? "button" : "div";
  return (
    <Tag
      id={rowId(e)}
      {...(onSelect ? { type: "button" as const, onClick: () => onSelect(e.n, e.day), "aria-pressed": selected } : {})}
      className={cn(
        "grid min-h-10 w-full items-center gap-x-3 border-b border-divider px-4 py-2 text-left font-mono text-data text-copy [contain-intrinsic-size:auto_40px] [content-visibility:auto]",
        chain ? LOG_COLS_FULL : LOG_COLS_SHORT,
        flag && "bg-flag-bg",
        onSelect && !flag && "hover:bg-inset",
        selected && "relative z-1 shadow-[inset_3px_0_0_var(--ink)] outline-1 -outline-offset-1 outline-ink",
      )}
    >
      <span className="text-subtle">{e.n.toLocaleString("en-GB")}</span>
      <span>{e.time}</span>
      <span className={cn("truncate", chain ? "@max-4xl:hidden" : "@max-2xl:hidden")}>{e.by}</span>
      <span className={cn("truncate", chain ? "@max-4xl:hidden" : "@max-2xl:hidden")}>{e.kind}</span>
      <span className="truncate font-sans text-body-sm text-ink">{e.summary}</span>
      <span className={cn("flex items-center truncate", chain ? "@max-4xl:hidden" : "@max-2xl:hidden")}>
        {flag ? <span className="truncate text-flag">{flag.logRule}</span> : e.judged ? <JudgedTag /> : null}
      </span>
      {chain && (
        <span className="flex items-center gap-1.5 text-subtle @max-4xl:hidden">
          {short(e.prev)}
          <svg width="18" height="8" viewBox="0 0 18 8" aria-hidden="true">
            <path d="M0 4 H15 M12 1 L16 4 L12 7" fill="none" stroke="var(--ghost)" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span className="text-ink">{short(e.hash)}</span>
        </span>
      )}
      <span className="flex justify-end">
        {flag ? (
          <Glyph name={flag.glyph} size={20} />
        ) : e.judged ? (
          <Glyph name="verdicts/needs-a-look" size={20} />
        ) : null}
      </span>
    </Tag>
  );
});

export function LogHead({ chain = true }: { chain?: boolean }) {
  const hide = chain ? "@max-4xl:hidden" : "@max-2xl:hidden";
  return (
    <div
      className={cn(
        "grid items-center gap-x-3 border-b border-line px-4 py-2 font-mono text-data-sm text-subtle",
        chain ? LOG_COLS_FULL : LOG_COLS_SHORT,
      )}
    >
      <span>#</span>
      <span>time</span>
      <span className={hide}>by</span>
      <span className={hide}>kind</span>
      <span>what</span>
      <span className={hide}>rule</span>
      {chain && <span className="@max-4xl:hidden">prev → hash</span>}
      <span />
    </div>
  );
}

export function ChainFooter({
  state,
  total,
  className,
}: {
  state: { intact: true } | { intact: false; brokenAt: number };
  total: number;
  className?: string;
}) {
  return state.intact ? (
    <p className={cn("flex items-center gap-2 font-mono text-data text-subtle", className)}>
      <Glyph name="verdicts/clear" size={20} />
      chain intact · {total.toLocaleString("en-GB")} events · append only
    </p>
  ) : (
    <p className={cn("flex items-center gap-2 font-mono text-data text-flag", className)}>
      <Glyph name="verdicts/broke-a-rule" size={20} />
      chain broken at #{state.brokenAt.toLocaleString("en-GB")}
    </p>
  );
}
