import { useId, useState, type ReactNode } from "react";

import { cn } from "@/lib/utils";

import { Glyph } from "./Glyph";

/** One headline number on the Today and Week dashboards, with its Canopy icon in the top right corner. */
export function Stat({
  value,
  label,
  icon,
  alert,
}: {
  value: number;
  label: string;
  icon: string;
  alert?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex flex-col gap-2 rounded-lg border px-4 py-3",
        alert ? "border-flag-border bg-flag-bg" : "border-line bg-surface",
      )}
    >
      <dt
        className={cn(
          "grid grid-cols-[minmax(0,1fr)_auto] items-start gap-2 text-body-sm font-semibold",
          alert ? "text-flag" : "text-copy",
        )}
      >
        <span className="min-w-0 pt-1">{label}</span>
        <span
          className={cn(
            "flex size-8 shrink-0 items-center justify-center rounded-full border bg-surface",
            alert ? "border-flag-border" : "border-line",
          )}
        >
          <Glyph name={icon} size={20} />
        </span>
      </dt>
      <dd className={cn("font-mono text-h2 font-semibold", alert ? "text-flag" : "text-ink")}>
        {value}
      </dd>
    </div>
  );
}

/** A table the reader opens only when they want it; closed, it is one quiet row. */
export function Reveal({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div className="flex flex-col border-t border-divider pt-2">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(!open)}
        className="grid h-10 grid-cols-[minmax(0,1fr)_auto] items-center gap-3 rounded-sm px-3 text-left hover:bg-inset"
      >
        <span className="truncate text-body-sm font-semibold text-ink">{label}</span>
        <span className="flex items-center gap-2 text-caption text-subtle">
          {open ? "Hide" : "Show"}
          <span
            aria-hidden="true"
            className={cn(
              "text-title text-ink transition-transform duration-200",
              open && "rotate-90",
            )}
          >
            ›
          </span>
        </span>
      </button>
      <div
        className={cn(
          "grid transition-[grid-template-rows] duration-300 ease-out",
          open ? "grid-rows-[1fr]" : "grid-rows-[0fr]",
        )}
      >
        <div id={id} className="min-h-0 overflow-hidden" inert={!open}>
          <div className="flex flex-col pt-3">{children}</div>
        </div>
      </div>
    </div>
  );
}

export interface TrendPoint {
  key: string;
  /** Under the point: a day or an hour. */
  label: string;
  /** null = not happened yet. */
  flagged: number | null;
  resolved: number;
  strong?: boolean;
  aria: string;
}

type XY = readonly [number, number];
/** Soft S-curves between points; never overshoots a value. */
const curve = (pts: readonly XY[]) =>
  pts
    .slice(1)
    .map(([x, y], i) => {
      const [px, py] = pts[i] ?? [x, y];
      const mx = (px + x) / 2;
      return `C ${mx} ${py} ${mx} ${y} ${x} ${y}`;
    })
    .join(" ");
const at = ([x, y]: XY) => `${x} ${y}`;

/**
 * Flagged against resolved as two lines in the trace's own strokes: the warm line is
 * what was flagged, the dotted one what was resolved, and the tinted gap between them
 * is what still needs the owner.
 */
export function TrendChart({
  points,
  wrap,
}: {
  points: readonly TrendPoint[];
  /** Makes a column a link or a button; a plain column when left out. */
  wrap?: (p: TrendPoint, className: string, children: ReactNode) => ReactNode;
}) {
  const n = points.length;
  const max = Math.max(1, ...points.map((p) => p.flagged ?? 0));
  const x = (i: number) => ((i + 0.5) / n) * 100;
  const y = (v: number) => 100 - (v / max) * 100;
  const live = points.flatMap((p, i) => (p.flagged === null ? [] : [{ p, i, f: p.flagged }]));
  const flagged = live.map(({ i, f }): XY => [x(i), y(f)]);
  const resolved = live.map(({ p, i }): XY => [x(i), y(p.resolved)]);
  const first = flagged[0];
  const last = flagged[flagged.length - 1];
  const firstR = resolved[0];
  const lastR = resolved[resolved.length - 1];
  const back = resolved.slice().reverse();
  const hasGap = live.some(({ p, f }) => f > p.resolved);

  return (
    <div className="flex flex-col gap-2">
      <div className="relative h-48">
        {/* the plot */}
        <div className="pointer-events-none absolute inset-x-0 top-9 bottom-9">
          <span className="absolute inset-x-0 top-0 border-t border-dashed border-divider" />
          <span className="absolute inset-x-0 bottom-0 border-b border-line" />
          <span className="absolute top-0 left-0 -translate-y-1/2 bg-surface pr-1 font-mono text-data-xs text-subtle">
            {max}
          </span>
          <span className="absolute bottom-0 left-0 translate-y-1/2 bg-surface pr-1 font-mono text-data-xs text-subtle">
            0
          </span>
          {first && last && firstR && lastR && (
            <svg
              viewBox="0 0 100 100"
              preserveAspectRatio="none"
              className="absolute inset-0 h-full w-full overflow-visible"
              aria-hidden="true"
            >
              <defs>
                <linearGradient
                  id="trend-warm"
                  gradientUnits="userSpaceOnUse"
                  x1="0"
                  x2="100"
                  y1="0"
                  y2="0"
                >
                  <stop offset="0" stopColor="var(--butter)" />
                  <stop offset="0.5" stopColor="var(--tangerine)" />
                  <stop offset="1" stopColor="var(--coral)" />
                </linearGradient>
              </defs>
              <path
                d={`M ${at(firstR)} ${curve(resolved)} L ${lastR[0]} 100 L ${firstR[0]} 100 Z`}
                fill="var(--surface-inset)"
              />
              {hasGap && (
                <path
                  d={`M ${at(first)} ${curve(flagged)} L ${at(lastR)} ${curve(back)} Z`}
                  fill="var(--flag-bg)"
                />
              )}
              <path
                d={`M ${at(first)} ${curve(flagged)}`}
                fill="none"
                stroke="url(#trend-warm)"
                strokeWidth={2.4}
                strokeLinecap="round"
                vectorEffect="non-scaling-stroke"
              />
              <path
                d={`M ${at(firstR)} ${curve(resolved)}`}
                fill="none"
                stroke="var(--edge)"
                strokeWidth={1.8}
                strokeDasharray="0.1 5"
                strokeLinecap="round"
                vectorEffect="non-scaling-stroke"
              />
            </svg>
          )}
          {points.map((p, i) => {
            const f = p.flagged;
            const pos = (v: number) => ({ left: `${x(i)}%`, top: `${y(v)}%` });
            const mark = "absolute -translate-x-1/2 -translate-y-1/2 rounded-full";
            if (f === null)
              return (
                <span
                  key={p.key}
                  style={pos(0)}
                  className={cn(mark, "size-2 border border-line-strong bg-surface")}
                />
              );
            const open = f - p.resolved;
            return (
              <span key={p.key}>
                {open > 0 && (
                  <span
                    style={pos(p.resolved)}
                    className={cn(mark, "size-2 bg-edge ring-2 ring-surface")}
                  />
                )}
                {f === 0 ? (
                  <span
                    style={pos(0)}
                    className={cn(mark, "size-2 bg-line-strong ring-2 ring-surface")}
                  />
                ) : open > 0 ? (
                  <span
                    style={pos(f)}
                    className={cn(mark, "size-4 border border-flag bg-flag shadow-halo-flag")}
                  />
                ) : (
                  <span
                    style={pos(f)}
                    className={cn(
                      mark,
                      "flex size-6 items-center justify-center border border-line-strong bg-surface shadow-elev-1",
                    )}
                  >
                    <Glyph name="icons/tick" size={16} />
                  </span>
                )}
                {f > 0 && (
                  <span
                    style={pos(f)}
                    className={cn(
                      "absolute -translate-x-1/2 -translate-y-[calc(100%+14px)] font-mono text-data font-semibold",
                      open > 0 ? "text-flag" : "text-ink",
                    )}
                  >
                    {f}
                  </span>
                )}
              </span>
            );
          })}
        </div>

        {/* one column per point: the label, and what to open */}
        <ol
          className="absolute inset-0 grid"
          style={{ gridTemplateColumns: `repeat(${n}, minmax(0, 1fr))` }}
        >
          {points.map((p) => {
            const cls = cn(
              "flex h-full w-full flex-col items-center justify-end rounded-md pb-1.5 font-mono text-data-xs transition-colors duration-150",
              p.strong ? "font-semibold text-ink" : "text-subtle",
              p.flagged === null && "opacity-60",
            );
            const label = <span aria-hidden="true">{p.label}</span>;
            return (
              <li key={p.key}>
                {wrap && p.flagged !== null ? (
                  wrap(p, cn(cls, "hover:bg-ink/[0.035]"), label)
                ) : (
                  <div className={cls}>
                    <span className="sr-only">{p.aria}</span>
                    {label}
                  </div>
                )}
              </li>
            );
          })}
        </ol>
      </div>

      <ul
        className="flex flex-wrap items-center gap-x-5 gap-y-1 text-caption text-subtle"
        aria-hidden="true"
      >
        <li className="flex items-center gap-2">
          <span className="h-[3px] w-6 rounded-full bg-linear-to-r from-butter via-tangerine to-coral" />
          Flagged
        </li>
        <li className="flex items-center gap-2">
          <svg width="24" height="4" className="overflow-visible">
            <line
              x1="1"
              x2="23"
              y1="2"
              y2="2"
              stroke="var(--edge)"
              strokeWidth={1.8}
              strokeDasharray="0.1 5"
              strokeLinecap="round"
            />
          </svg>
          Resolved
        </li>
        <li className="flex items-center gap-2">
          <span className="size-2.5 rounded-full bg-flag" />
          Needs you
        </li>
      </ul>
    </div>
  );
}
