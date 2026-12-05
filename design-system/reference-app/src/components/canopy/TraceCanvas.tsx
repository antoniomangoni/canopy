import "d3-transition";

import { Link, useNavigate } from "@tanstack/react-router";
import { select } from "d3-selection";
import { zoom, zoomIdentity, type ZoomBehavior } from "d3-zoom";
import { Fragment, useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from "react";

import { FLAGS, getFlag, type FlagId } from "@/lib/canopy/flags";
import {
  childrenOf,
  COL_TITLES,
  COL_X,
  getMap,
  judgedEventNumber,
  MAP_H,
  MAP_W,
  type MapEdge,
  type MapNode,
  type Scope,
  weekChildrenOf,
} from "@/lib/canopy/map";
import { DAYS } from "@/lib/canopy/record";
import { repeatForFlag } from "@/lib/canopy/repeats";
import { useFine } from "@/lib/canopy/store";
import { cn } from "@/lib/utils";

import { tickFlag } from "./FlagCard";
import { Glyph } from "./Glyph";
import { ConfChip, JudgedTag, NotClearedTag, Tip } from "./ui";

export type Focus =
  | { kind: "all" }
  | { kind: "doer"; id: string }
  | { kind: "group"; id: string }
  | { kind: "flag"; id: FlagId };

export const focusKey = (f: Focus) => (f.kind === "all" ? "all" : `${f.kind}:${f.id}`);

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}
interface View {
  x: number;
  y: number;
  k: number;
}

const CHILD_X = COL_X[3];
const CHILD_W = 240;
const CHILD_H = 44;
const CHILD_PITCH = 52;

// ---- motion: the camera and the pulse follow a flag's path on the same clock ------
const LEAD = 900; // one long glide to where the path starts
const STEP = 1050; // one branch
const WAKE = 700; // a box fading up as the line reaches it
const EXPAND_H = 176; // room the opened flag box needs below itself
const REPEAT_H = 34; // plus the heading of its "times this week" list
const REPEAT_ROW = 24; // and each day in it
const expandH = (repeat: number) => EXPAND_H + (repeat > 1 ? REPEAT_H + repeat * REPEAT_ROW : 0);

// ---- geometry -----------------------------------------------------------------
function bezier(x1: number, y1: number, x2: number, y2: number) {
  const mx = (x1 + x2) / 2;
  return `M${x1},${y1}C${mx},${y1} ${mx},${y2} ${x2},${y2}`;
}

/** A branch: a filled S-curve, thick at its source and thin at its target. */
function taper(x1: number, y1: number, x2: number, y2: number, w1: number, w2: number) {
  const mx = (x1 + x2) / 2;
  const N = 20;
  const left: string[] = [];
  const right: string[] = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const u = 1 - t;
    const x = u * u * u * x1 + 3 * u * u * t * mx + 3 * u * t * t * mx + t * t * t * x2;
    const y = u * u * u * y1 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y2;
    const dx = 3 * u * u * (mx - x1) + 3 * t * t * (x2 - mx);
    const dy = 6 * u * t * (y2 - y1);
    const len = Math.hypot(dx, dy) || 1;
    const w = (w1 + (w2 - w1) * t) / 2;
    const nx = (-dy / len) * w;
    const ny = (dx / len) * w;
    left.push(`${(x + nx).toFixed(1)},${(y + ny).toFixed(1)}`);
    right.unshift(`${(x - nx).toFixed(1)},${(y - ny).toFixed(1)}`);
  }
  return `M${left.join("L")}L${right.join("L")}Z`;
}

const RAMP: Array<[number, number, number]> = [
  [245, 207, 106],
  [247, 162, 75],
  [242, 120, 154],
];
function rampColor(f: number) {
  const t = Math.min(1, Math.max(0, f)) * 2;
  const a = RAMP[t < 1 ? 0 : 1] as [number, number, number];
  const b = RAMP[t < 1 ? 1 : 2] as [number, number, number];
  const p = t < 1 ? t : t - 1;
  const c = a.map((v, i) => Math.round(v + ((b[i] ?? v) - v) * p));
  return `rgb(${c.join(" ")})`;
}

const union = (boxes: Box[]): Box => {
  const x = Math.min(...boxes.map((b) => b.x));
  const y = Math.min(...boxes.map((b) => b.y));
  const r = Math.max(...boxes.map((b) => b.x + b.w));
  const btm = Math.max(...boxes.map((b) => b.y + b.h));
  return { x, y, w: r - x, h: btm - y };
};

// ---- node look -----------------------------------------------------------------
const nodeLook: Record<MapNode["state"], string> = {
  normal: "border border-line-strong bg-surface shadow-elev-1 hover:shadow-elev-2",
  input: "border-[1.2px] border-ink bg-cream shadow-elev-1 hover:shadow-elev-2",
  system: "border-[1.2px] border-ink bg-cream shadow-elev-1 hover:shadow-elev-2",
  commitment: "border border-line-strong bg-surface shadow-elev-1 hover:shadow-elev-2",
  look: "border-2 border-look bg-surface shadow-elev-1 hover:shadow-elev-2",
  flagged: "border-2 border-flag bg-flag-bg shadow-halo-flag",
  missing: "border-2 border-dashed border-flag bg-flag-bg shadow-halo-flag",
  conf: "border-[1.6px] border-conf bg-conf-bg shadow-elev-1 hover:shadow-elev-2",
};

export function TraceCanvas({
  focus,
  onFocus,
  variant = "full",
  scope = "day",
  homeFlag = null,
  showJump = false,
  hiddenFlags = [],
  className,
}: {
  focus: Focus;
  onFocus: (f: Focus) => void;
  variant?: "full" | "mini";
  /** One day, or the whole week's counts through the same map. */
  scope?: Scope;
  /** On the trace detail screen: the flag this view belongs to. */
  homeFlag?: FlagId | null;
  showJump?: boolean;
  hiddenFlags?: FlagId[];
  className?: string;
}) {
  const { nodes, edges } = getMap(scope);
  const whole = scope === "week" ? "Whole week" : "Whole café";
  const navigate = useNavigate();
  const uid = useId().replace(/[^a-zA-Z0-9]/g, "");
  const boxRef = useRef<HTMLDivElement>(null);
  const layerRef = useRef<HTMLDivElement>(null);
  const zoomRef = useRef<ZoomBehavior<HTMLDivElement, unknown> | null>(null);
  const fitted = useRef(false);
  const [ready, setReady] = useState(false);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [view, setView] = useState<View>({ x: 0, y: 0, k: 1 });
  const [hover, setHover] = useState<string | null>(null);
  const [run, setRun] = useState(0);
  const [arrived, setArrived] = useState<string | null>(null);
  const played = useRef<string | null>(null);
  const timer = useRef<number | null>(null);
  const fine = useFine();
  const full = variant === "full";
  const flagFocus = focus.kind === "flag" ? focus.id : null;
  const playKey = `${focusKey(focus)}#${run}`;
  const lead = full ? LEAD : 160;

  // the flag's path, source first, and when the pulse reaches each box
  const path = useMemo(() => {
    const steps = flagFocus ? edges.filter((e) => e.flagId === flagFocus) : [];
    const edgeAt = new Map(steps.map((e, i) => [e.id, lead + i * STEP]));
    const nodeAt = new Map<string, number>();
    steps.forEach((e, i) => {
      if (i === 0) nodeAt.set(e.from, 0);
      nodeAt.set(e.to, lead + (i + 1) * STEP - WAKE * 0.6);
    });
    return { steps, edgeAt, nodeAt, total: lead + steps.length * STEP };
  }, [flagFocus, edges, lead]);
  const opened = full && flagFocus !== null && arrived === playKey;

  const byId = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const focusNode =
    focus.kind === "group" || focus.kind === "doer" ? byId.get(focus.id) : undefined;

  // ---- level 2: the single actions behind a grouped node ------------------------
  const kids = useMemo(() => {
    if (focus.kind !== "group" || !focusNode) return null;
    const { items, more } = scope === "week" ? weekChildrenOf(focusNode) : childrenOf(focusNode);
    if (items.length === 0) return null;
    const rows = items.length + (more > 0 ? 1 : 0);
    const top = focusNode.y + focusNode.h / 2 - ((rows - 1) * CHILD_PITCH + CHILD_H) / 2;
    return {
      parent: focusNode,
      more,
      items: items.map((it, i) => ({ ...it, x: CHILD_X, y: top + i * CHILD_PITCH })),
      moreY: top + items.length * CHILD_PITCH,
    };
  }, [focus.kind, focusNode, scope]);

  // ---- which nodes belong to the current focus -----------------------------------
  const active = useMemo(() => {
    if (focus.kind === "all") return null;
    const ids = new Set<string>();
    if (focus.kind === "flag") {
      nodes.forEach((n) => n.paths.includes(focus.id) && ids.add(n.id));
      return ids;
    }
    const doer = focus.kind === "doer" ? focus.id : (byId.get(focus.id)?.doer ?? "");
    ids.add(doer);
    edges.forEach((e) => e.to === doer && ids.add(e.from));
    if (focus.kind === "doer") {
      nodes.forEach((n) => n.doer === doer && ids.add(n.id));
    } else {
      ids.add(focus.id);
      nodes.forEach((n) => n.parent === focus.id && ids.add(n.id));
    }
    return ids;
  }, [focus, nodes, edges, byId]);

  const hoverSet = useMemo(() => {
    if (!hover || focus.kind !== "all" || !full) return null;
    const ids = new Set([hover]);
    edges.forEach((e) => {
      if (e.from === hover) ids.add(e.to);
      if (e.to === hover) ids.add(e.from);
    });
    return ids;
  }, [hover, focus.kind, edges, full]);

  const nodeOpacity = (n: MapNode) => {
    if (!active) return hoverSet && !hoverSet.has(n.id) ? 0.4 : 1;
    if (active.has(n.id)) return 1;
    if (focus.kind === "flag") return 0;
    return kids && n.col === 3 ? 0 : 0.22;
  };
  const edgeOpacity = (e: MapEdge) => {
    if (!active) return hover && hoverSet && e.from !== hover && e.to !== hover ? 0.4 : 1;
    if (focus.kind === "flag") return e.flagId === focus.id ? 1 : 0;
    const a = byId.get(e.from);
    const b = byId.get(e.to);
    if (!a || !b) return 0;
    return Math.min(
      active.has(a.id) && active.has(b.id) ? 1 : 0.16,
      nodeOpacity(a),
      nodeOpacity(b),
    );
  };
  const pathOpacity = (id: string) => {
    const n = byId.get(id);
    return n ? nodeOpacity(n) : 0;
  };

  // ---- camera --------------------------------------------------------------------
  const target = useMemo<Box>(() => {
    if (!active) return { x: 0, y: 0, w: MAP_W, h: MAP_H };
    const boxes: Box[] = nodes.filter((n) => active.has(n.id));
    if (kids) {
      boxes.push({ x: CHILD_X, y: kids.items[0]?.y ?? 0, w: CHILD_W, h: 1 });
      boxes.push({ x: CHILD_X, y: kids.moreY + (kids.more > 0 ? CHILD_H : 0), w: CHILD_W, h: 1 });
    }
    if (boxes.length === 0) return { x: 0, y: 0, w: MAP_W, h: MAP_H };
    if (focus.kind === "flag" && full) {
      const main = nodes.find((n) => n.main && n.flagId === focus.id);
      if (main) boxes.push({ x: main.x, y: main.y, w: main.w, h: main.h + expandH(main.repeat) });
    }
    const b = union(boxes);
    const pad = focus.kind === "flag" ? 36 : 40;
    return {
      x: b.x - pad,
      y: b.y - pad,
      w: b.w + pad * 2,
      h: b.h + pad * 2 + (focus.kind === "flag" ? 24 : 0),
    };
  }, [active, nodes, kids, focus, full]);

  const fitK = size.w && size.h ? Math.min(size.w / MAP_W, size.h / MAP_H) : 1;

  useEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setSize({ w: el.clientWidth, h: el.clientHeight }));
    ro.observe(el);
    setSize({ w: el.clientWidth, h: el.clientHeight });
    return () => ro.disconnect();
  }, []);

  const semantic = useRef<(k: number, cx: number, cy: number) => void>(() => {});
  semantic.current = (k, cx, cy) => {
    if (!full) return;
    if (focus.kind === "all" && k > fitK * 1.6) {
      // zoomed in far enough: open the branch nearest the middle of the view
      let best: MapNode | undefined;
      let bestD = Infinity;
      for (const n of nodes) {
        if (n.col !== 2) continue;
        const d = Math.hypot(n.x + n.w / 2 - cx, n.y + n.h / 2 - cy);
        if (d < bestD) {
          bestD = d;
          best = n;
        }
      }
      if (best)
        onFocus(best.flagId ? { kind: "flag", id: best.flagId } : { kind: "group", id: best.id });
    } else if (focus.kind !== "all" && k < fitK * 1.08) {
      onFocus({ kind: "all" });
    }
  };

  useEffect(() => {
    const el = boxRef.current;
    if (!el) return;
    const z = zoom<HTMLDivElement, unknown>()
      .scaleExtent([0.25, 2.6])
      .filter((ev: Event) => {
        const t = ev.target instanceof Element ? ev.target : null;
        if (t?.closest("[data-nozoom]")) return false;
        const m = ev as MouseEvent;
        return (!m.ctrlKey || ev.type === "wheel") && !m.button;
      })
      .on("zoom", (ev) => {
        const { x, y, k } = ev.transform;
        if (layerRef.current)
          layerRef.current.style.transform = `translate(${x}px,${y}px) scale(${k})`;
        setView({ x, y, k });
      })
      .on("end", (ev) => {
        if (!ev.sourceEvent) return;
        const { x, y, k } = ev.transform;
        semantic.current(k, (el.clientWidth / 2 - x) / k, (el.clientHeight / 2 - y) / k);
      });
    zoomRef.current = z;
    const sel = select(el);
    sel.call(z).on("dblclick.zoom", null);
    return () => {
      sel.on(".zoom", null);
    };
  }, []);

  const fKey = focusKey(focus);
  const { x: tx, y: ty, w: tw, h: th } = target;
  useEffect(() => {
    const el = boxRef.current;
    const z = zoomRef.current;
    if (!el || !z || !size.w || !size.h) return;
    // keep the path clear of the floating controls
    const roomy = full && size.w > 560;
    const inset = roomy ? { top: 52, bottom: 60, right: 0 } : { top: 0, bottom: 0, right: 0 };
    const aw = size.w - inset.right;
    const ah = size.h - inset.top - inset.bottom;
    const k = Math.min(aw / tw, ah / th, fKey === "all" ? 1.15 : 1.5);
    const t = zoomIdentity
      .translate(aw / 2 - k * (tx + tw / 2), inset.top + ah / 2 - k * (ty + th / 2))
      .scale(k);
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const sel = select(el);
    const stops = path.steps.length
      ? [path.steps[0]?.from ?? "", ...path.steps.map((e) => e.to)]
      : [];
    const fresh = stops.length > 0 && played.current !== playKey;
    if (stops.length === 0) played.current = null;
    if (fresh) {
      played.current = playKey;
      if (timer.current) window.clearTimeout(timer.current);
      timer.current = window.setTimeout(() => setArrived(playKey), calm ? 0 : path.total + 260);
    }
    if (calm || (!fitted.current && !(fresh && full))) sel.call(z.transform, t);
    else if (fresh && full) {
      // a slow reveal: one long glide in close to where the path starts, then a single
      // unbroken drift out to the whole path while the line draws itself
      const first = byId.get(stops[0] ?? "");
      const kf = Math.min(k * 1.14, 1.7);
      const cx = first ? (first.x + first.w / 2) * 0.35 + (tx + tw / 2) * 0.65 : tx + tw / 2;
      const cy = first ? (first.y + first.h / 2) * 0.35 + (ty + th / 2) * 0.65 : ty + th / 2;
      const near = zoomIdentity.translate(aw / 2 - kf * cx, inset.top + ah / 2 - kf * cy).scale(kf);
      if (!fitted.current) sel.call(z.transform, near);
      sel
        .transition()
        .duration(LEAD)
        .call(z.transform, near)
        .transition()
        .duration(path.total - LEAD + 400)
        .call(z.transform, t);
    } else sel.transition().duration(420).call(z.transform, t);
    fitted.current = true;
    setReady(true);
  }, [fKey, size.w, size.h, tx, ty, tw, th, full, playKey, path, byId]);

  useEffect(
    () => () => {
      if (timer.current) window.clearTimeout(timer.current);
    },
    [],
  );

  const zoomBy = (f: number) => {
    const el = boxRef.current;
    const z = zoomRef.current;
    if (el && z) select(el).transition().duration(200).call(z.scaleBy, f);
  };

  // ---- interaction ---------------------------------------------------------------
  const open = (n: MapNode) => {
    if (n.flagId) return onFocus({ kind: "flag", id: n.flagId });
    if (n.col === 1) return onFocus({ kind: "doer", id: n.id });
    if (n.col === 2) return onFocus({ kind: "group", id: n.id });
    const to = edges.find((e) => e.from === n.id)?.to;
    if (to) onFocus({ kind: "doer", id: to });
  };
  const stepBack = () => {
    if (focus.kind === "group") {
      const d = byId.get(focus.id)?.doer;
      onFocus(d ? { kind: "doer", id: d } : { kind: "all" });
    } else if (focus.kind !== "all") onFocus({ kind: "all" });
  };
  const onNodeKey = (ev: KeyboardEvent, n: MapNode) => {
    const seen = (id: string) => pathOpacity(id) > 0;
    let to: string | undefined;
    if (ev.key === "ArrowRight") to = edges.find((e) => e.from === n.id && seen(e.to))?.to;
    else if (ev.key === "ArrowLeft") to = edges.find((e) => e.to === n.id && seen(e.from))?.from;
    else if (ev.key === "ArrowUp" || ev.key === "ArrowDown") {
      const col = nodes.filter((m) => m.col === n.col && seen(m.id)).sort((a, b) => a.y - b.y);
      to = col[col.findIndex((m) => m.id === n.id) + (ev.key === "ArrowUp" ? -1 : 1)]?.id;
    } else return;
    ev.preventDefault();
    if (to)
      boxRef.current
        ?.querySelector<HTMLElement>(`[data-node="${to}"]`)
        ?.focus({ preventScroll: true });
  };

  const drawStyle = (e: MapEdge) => {
    const at = flagFocus === e.flagId ? path.edgeAt.get(e.id) : undefined;
    return at === undefined ? {} : { animationDelay: `${at}ms`, animationDuration: `${STEP}ms` };
  };
  const wake = (id: string) => {
    const at = path.nodeAt.get(id);
    return at === undefined ? {} : { animationDelay: `${at}ms` };
  };

  const anchor = (e: MapEdge) => {
    const a = byId.get(e.from);
    const b = byId.get(e.to);
    if (!a || !b) return null;
    return { x1: a.x + a.w, y1: a.y + a.h / 2, x2: b.x, y2: b.y + b.h / 2 };
  };

  const crumbs: Array<{ label: string; to: Focus | null }> = [
    { label: whole, to: { kind: "all" } },
  ];
  if (focus.kind === "doer") crumbs.push({ label: byId.get(focus.id)?.label ?? "", to: null });
  if (focus.kind === "group") {
    const d = byId.get(focusNode?.doer ?? "");
    if (d) crumbs.push({ label: d.label, to: { kind: "doer", id: d.id } });
    crumbs.push({ label: focusNode?.label ?? "", to: null });
  }
  if (focus.kind === "flag") {
    const f = getFlag(focus.id);
    crumbs.push({ label: f.by, to: null }, { label: f.title, to: null });
  }
  const jumpFlags = FLAGS.filter((f) => !hiddenFlags.includes(f.id));
  const mini = 148 / MAP_W;
  const wholeVisible =
    view.x >= -4 && view.y >= -4 && size.w / view.k >= MAP_W - 8 && size.h / view.k >= MAP_H - 80;

  return (
    <div
      ref={boxRef}
      role="group"
      aria-label="The café map. Scroll to zoom, drag to move, arrow keys to move between boxes."
      className={cn(
        "canvas-well relative isolate touch-none overflow-hidden rounded-lg select-none",
        "cursor-grab active:cursor-grabbing",
        className,
      )}
      onScroll={(ev) => {
        ev.currentTarget.scrollTop = 0;
        ev.currentTarget.scrollLeft = 0;
      }}
      onKeyDown={(ev) => ev.key === "Escape" && stepBack()}
    >
      <div
        ref={layerRef}
        data-ready={ready}
        className={cn(
          "absolute top-0 left-0 origin-top-left transition-opacity duration-200",
          !ready && "opacity-0",
        )}
        style={{ width: MAP_W, height: MAP_H }}
      >
        {/* column titles */}
        {COL_TITLES.map((t, i) => (
          <div
            key={t}
            className="label-overline absolute transition-opacity duration-200"
            style={{ left: COL_X[i as 0 | 1 | 2], top: 20, opacity: flagFocus ? 0 : 1 }}
          >
            {t}
          </div>
        ))}

        {/* edges */}
        <svg
          width={MAP_W}
          height={MAP_H}
          className="pointer-events-none absolute top-0 left-0 overflow-visible"
          aria-hidden="true"
        >
          <defs>
            <filter id={`${uid}-glow`} x="-20%" y="-200%" width="140%" height="500%">
              <feGaussianBlur stdDeviation="5" />
            </filter>
            <linearGradient id={`${uid}-look`} x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" stopColor={rampColor(0)} />
              <stop offset="1" stopColor={rampColor(0.5)} />
            </linearGradient>
            <linearGradient id={`${uid}-fade`} x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" stopColor="var(--coral)" />
              <stop offset="0.75" stopColor="var(--ghost)" />
            </linearGradient>
            {edges.map(
              (e, i) =>
                e.ramp && (
                  <linearGradient key={e.id} id={`${uid}-r${i}`} x1="0" x2="1" y1="0" y2="0">
                    <stop offset="0" stopColor={rampColor(e.ramp[0])} />
                    <stop offset="0.5" stopColor={rampColor((e.ramp[0] + e.ramp[1]) / 2)} />
                    <stop offset="1" stopColor={rampColor(e.ramp[1])} />
                  </linearGradient>
                ),
            )}
          </defs>

          {edges.map((e, i) => {
            const a = anchor(e);
            if (!a) return null;
            const op = edgeOpacity(e);
            const style = { opacity: op, transition: "opacity 200ms ease-out" };
            if (e.kind === "judged")
              return (
                <path
                  key={e.id}
                  d={bezier(a.x1, a.y1, a.x2, a.y2)}
                  fill="none"
                  stroke="var(--edge)"
                  strokeWidth={1.8}
                  strokeDasharray="0.1 5"
                  strokeLinecap="round"
                  style={style}
                />
              );
            if (e.kind === "fade")
              return (
                <line
                  key={`${e.id}-${flagFocus === e.flagId ? playKey : "n"}`}
                  x1={a.x1}
                  y1={a.y1}
                  x2={a.x2 + 2}
                  y2={a.y2 + 0.01}
                  stroke={`url(#${uid}-fade)`}
                  strokeWidth={2.4}
                  strokeLinecap="round"
                  style={{ ...style, ...drawStyle(e) }}
                  className={flagFocus === e.flagId ? "draw-once" : undefined}
                />
              );
            if (e.kind === "rec")
              return (
                <path
                  key={e.id}
                  d={taper(a.x1, a.y1, a.x2, a.y2, 2.6, 1.3)}
                  fill="var(--edge)"
                  style={style}
                />
              );
            const hot = e.kind === "hot";
            const d = taper(a.x1, a.y1, a.x2, a.y2, hot ? 4.6 : 3.9, hot ? 2.8 : 2.2);
            const fill = hot ? `url(#${uid}-r${i})` : `url(#${uid}-look)`;
            return (
              <g
                key={`${e.id}-${flagFocus === e.flagId ? playKey : "n"}`}
                style={{ ...style, ...drawStyle(e) }}
                className={flagFocus && flagFocus === e.flagId ? "draw-once" : undefined}
              >
                <path d={d} fill={fill} filter={`url(#${uid}-glow)`} opacity={0.45} />
                <path d={d} fill={fill} />
              </g>
            );
          })}

          {/* no source: dots lengthen into the line */}
          {(() => {
            const s = byId.get("seed");
            if (!s) return null;
            const cy = s.y + s.h / 2;
            return (
              <g style={{ opacity: pathOpacity("seed"), transition: "opacity 200ms ease-out" }}>
                <circle
                  cx={s.x + 30}
                  cy={cy}
                  r={9}
                  fill="none"
                  stroke="var(--flag)"
                  strokeWidth={1.6}
                  strokeDasharray="0.1 5.1"
                  strokeLinecap="round"
                />
                <line
                  x1={s.x + 46}
                  y1={cy}
                  x2={s.x + s.w}
                  y2={cy}
                  stroke={rampColor(0.08)}
                  strokeWidth={2.2}
                  strokeLinecap="round"
                  strokeDasharray="0.1 5 0.1 5 0.1 5 2 5 4 5 7 5 11 5 16 5 24 5 400"
                />
              </g>
            );
          })()}

          {/* level 2 branches */}
          {kids &&
            [...kids.items.map((c) => c.y), ...(kids.more > 0 ? [kids.moreY] : [])].map((y, i) => (
              <path
                key={`${kids.parent.id}-${i}`}
                className="rise-in"
                d={taper(
                  kids.parent.x + kids.parent.w,
                  kids.parent.y + kids.parent.h / 2,
                  CHILD_X,
                  y + CHILD_H / 2,
                  2.2,
                  1,
                )}
                fill="var(--edge)"
              />
            ))}
        </svg>

        {/* the pulse that travels the path */}
        {path.steps.map((e) => {
          const a = anchor(e);
          if (!a) return null;
          return (
            <span
              key={`${e.id}-${playKey}`}
              aria-hidden="true"
              className={cn(
                "pointer-events-none absolute top-0 left-0 z-10 size-2.5 rounded-full border-2 border-coral bg-surface shadow-pulse",
                e.kind === "fade" ? "travel-fade" : "travel",
              )}
              style={{
                offsetPath: `path("${bezier(a.x1, a.y1, a.x2, a.y2)}")`,
                animationDelay: `${path.edgeAt.get(e.id) ?? 0}ms`,
                animationDuration: `${STEP}ms`,
              }}
            />
          );
        })}

        {/* flagged boxes: the box itself opens to show the issue */}
        {nodes.map((n) => {
          if (!n.main || !n.flagId) return null;
          const flag = getFlag(n.flagId);
          const mine = flagFocus === n.flagId;
          const open = mine && opened;
          const ticked = fine[flag.id];
          const again = n.repeat > 1 ? repeatForFlag(flag) : null;
          return (
            <div
              key={`${n.id}-${mine ? playKey : "n"}`}
              data-shell={n.id}
              className={cn(
                "absolute overflow-hidden rounded-md transition-[opacity,box-shadow,border-color] duration-200 ease-out",
                nodeLook[n.state],
                mine && "arrive",
                open && "border-2 border-flag shadow-halo-flag",
              )}
              style={{
                left: n.x,
                top: n.y,
                width: n.w,
                minHeight: n.h,
                paddingTop: n.h - 4,
                opacity: nodeOpacity(n),
                ...(mine ? wake(n.id) : {}),
              }}
            >
              <div
                className={cn(
                  "grid transition-[grid-template-rows] duration-500 ease-in-out",
                  open ? "grid-rows-[1fr]" : "grid-rows-[0fr]",
                )}
              >
                <div className="min-h-0 overflow-hidden" inert={!open}>
                  <div
                    data-nozoom
                    className="flex cursor-default flex-col gap-2.5 border-t border-flag-border px-4 pt-2.5 pb-3 select-text"
                  >
                    <p className="text-caption text-copy">{flag.body}</p>
                    {again && (
                      <div className="flex flex-col gap-1 border-t border-flag-border pt-2">
                        <p className="text-caption font-semibold text-flag">
                          {again.occurrences.length} times this week
                        </p>
                        <ul className="flex flex-col">
                          {again.occurrences.map((o) => (
                            <li key={o.key}>
                              <Link
                                to="/log"
                                search={{ day: DAYS[o.day]?.key ?? "", event: o.n }}
                                title={o.summary}
                                className="flex h-6 items-baseline gap-2 rounded-sm hover:bg-surface"
                              >
                                <span className="w-18 shrink-0 font-mono text-data-xs text-subtle">
                                  {o.flagId ? "Today" : DAYS[o.day]?.short} {o.time}
                                </span>
                                <span className="truncate text-caption text-copy">
                                  {o.flagId
                                    ? fine[o.flagId]
                                      ? "resolved"
                                      : "needs you"
                                    : "resolved"}
                                </span>
                              </Link>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    <div className="flex flex-wrap items-center gap-1.5">
                      {!homeFlag && (
                        <Link
                          to="/trace/$flagId"
                          params={{ flagId: flag.id }}
                          className="inline-flex h-7 items-center gap-1 rounded-full bg-ink pr-3 pl-2 text-caption font-semibold text-primary-foreground hover:bg-ink-hover"
                        >
                          <Glyph name="icons/zoom" size={16} />
                          See the trace
                        </Link>
                      )}
                      {ticked ? (
                        <span className="inline-flex h-7 items-center gap-1 text-caption text-subtle">
                          <Glyph name="icons/tick" size={16} />
                          Resolved · {ticked.by} {ticked.at}
                        </span>
                      ) : (
                        <button
                          type="button"
                          onClick={() => tickFlag(flag)}
                          className="inline-flex h-7 items-center gap-1 rounded-full border border-ink pr-3 pl-2 text-caption font-semibold text-ink hover:bg-surface"
                        >
                          <Glyph name="icons/tick" size={16} />
                          Resolve
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          );
        })}

        {/* nodes */}
        {nodes.map((n) => {
          const op = nodeOpacity(n);
          const onPath = flagFocus !== null && path.nodeAt.has(n.id);
          const shelled = n.main;
          const common = {
            "data-node": n.id,
            tabIndex: op === 0 ? -1 : 0,
            onClick: () => open(n),
            onKeyDown: (ev: KeyboardEvent) => onNodeKey(ev, n),
            onMouseEnter: () => setHover(n.id),
            onMouseLeave: () => setHover(null),
            style: {
              left: n.x,
              top: n.y,
              width: n.w,
              height: n.h,
              opacity: op,
              ...(onPath ? wake(n.id) : {}),
            },
          };
          const base = cn(
            "absolute text-left transition-[opacity,box-shadow,transform] duration-200 ease-out",
            op === 0 && "pointer-events-none",
            onPath && "arrive",
          );
          if (n.shape === "seed")
            return (
              <button key={n.id} type="button" {...common} className={cn(base, "rounded-md")}>
                <span className="absolute top-10.5 left-1 font-mono text-data-sm text-flag">
                  {n.label}
                </span>
              </button>
            );
          return (
            <button
              key={shelled || onPath ? `${n.id}-${onPath ? playKey : "n"}` : n.id}
              type="button"
              {...common}
              aria-label={`${n.label}. ${n.sub}${n.main ? ". Flagged" : ""}${n.repeat > 1 ? `, ${n.repeat} times this week` : ""}`}
              aria-expanded={shelled ? flagFocus === n.flagId && opened : undefined}
              className={cn(
                base,
                "flex flex-col justify-center rounded-md px-4",
                shelled ? "" : cn("hover:-translate-y-px", nodeLook[n.state]),
                focus.kind !== "all" &&
                  focus.kind !== "flag" &&
                  focus.id === n.id &&
                  "shadow-elev-2 ring-2 ring-ink",
              )}
            >
              <span className="truncate font-mono text-data-sm text-subtle">{n.sub}</span>
              <span className="truncate text-body-sm font-semibold text-ink">{n.label}</span>
              {n.state === "system" && (
                <span className="absolute right-3 bottom-1.5 left-3 h-px bg-ink/50" />
              )}
              {n.state === "look" && (
                <span className="absolute -top-3 -right-3 flex size-7 items-center justify-center rounded-full border border-look bg-look-bg shadow-elev-1">
                  <svg viewBox="0 0 24 24" className="size-4" aria-hidden="true">
                    <path
                      d="M12 5 L20 18.5 L4 18.5 Z"
                      fill="none"
                      stroke="var(--tangerine)"
                      strokeWidth={2}
                      strokeLinejoin="round"
                    />
                  </svg>
                </span>
              )}
              {n.main && n.flagId && (
                <span
                  className={cn(
                    "absolute -top-3.5 -right-3.5 flex h-8 items-center justify-center gap-0.5 rounded-full border border-flag-border bg-surface shadow-elev-2",
                    n.repeat > 1 ? "pr-2.5 pl-1.5" : "w-8",
                  )}
                >
                  <Glyph name={getFlag(n.flagId).glyph} size={20} />
                  {n.repeat > 1 && (
                    <span className="font-mono text-data-sm font-semibold text-flag">
                      ×{n.repeat}
                    </span>
                  )}
                </span>
              )}
              {n.group && n.col === 2 && (
                <span className="absolute top-1/2 right-3 -translate-y-1/2 text-body-sm text-ghost">
                  ›
                </span>
              )}
            </button>
          );
        })}

        {/* flag furniture that sits on the map */}
        {(() => {
          const list = byId.get("conf-list");
          const promo = byId.get("mkt-promo");
          const box = byId.get("promobox");
          const judgedEdge = edges.find((e) => e.kind === "judged");
          const judged = judgedEdge ? anchor(judgedEdge) : null;
          const fade = { transition: "opacity 200ms ease-out" };
          return (
            <Fragment>
              {list && (
                <div
                  className="pointer-events-none absolute"
                  style={{
                    left: list.x + 12,
                    top: list.y - 13,
                    opacity: pathOpacity(list.id),
                    ...fade,
                  }}
                >
                  <ConfChip className="h-6 shadow-elev-1" />
                </div>
              )}
              {promo && box && (
                <div
                  className="pointer-events-none absolute flex size-10 items-center justify-center rounded-md border border-line-strong bg-cream shadow-elev-2"
                  style={{
                    left: (promo.x + promo.w + box.x) / 2 - 20,
                    top: promo.y + promo.h / 2 - 20,
                    opacity: pathOpacity(box.id),
                    ...fade,
                  }}
                >
                  <Glyph name="flags/confidential-broken-light" size={24} />
                </div>
              )}
              {box && (
                <div
                  className="pointer-events-none absolute"
                  style={{
                    left: box.x,
                    top: box.y,
                    width: box.w,
                    opacity: pathOpacity(box.id),
                    ...fade,
                  }}
                >
                  <span className="absolute -top-4.5 left-1 font-mono text-data-xs text-subtle">
                    cleared for: open
                  </span>
                  <NotClearedTag className="absolute top-15 left-0" />
                </div>
              )}
              {judged && judgedEdge && (
                <button
                  type="button"
                  data-nozoom
                  onClick={() =>
                    void navigate({ to: "/log", search: { event: judgedEventNumber() } })
                  }
                  aria-label="Judged by Canopy's model. See the events it rests on."
                  className="absolute -translate-x-1/2 -translate-y-1/2 rounded-full"
                  style={{
                    left: (judged.x1 + judged.x2) / 2,
                    top: (judged.y1 + judged.y2) / 2,
                    opacity: edgeOpacity(judgedEdge),
                    ...fade,
                  }}
                >
                  <JudgedTag />
                </button>
              )}
            </Fragment>
          );
        })()}

        {/* level 2: single actions */}
        {kids && (
          <Fragment key={kids.parent.id}>
            {kids.items.map((c, i) => {
              const style = {
                left: c.x,
                top: c.y,
                width: CHILD_W,
                height: CHILD_H,
                animationDelay: `${i * 30}ms`,
              };
              const body = (
                <Fragment>
                  <span className="font-mono text-data-xs text-subtle">{c.sub}</span>
                  <span className="truncate text-caption font-semibold text-ink">{c.label}</span>
                </Fragment>
              );
              const look =
                "rise-in absolute flex flex-col justify-center rounded-md border border-line-strong bg-surface px-3 shadow-elev-1";
              const lift =
                "transition-[box-shadow,transform] duration-150 hover:-translate-y-px hover:shadow-elev-2";
              if (c.to === null)
                return (
                  <div key={c.n} data-nozoom className={cn(look, "cursor-default")} style={style}>
                    {body}
                  </div>
                );
              if (c.to === "day")
                return (
                  <Link
                    key={c.n}
                    to="/log"
                    search={{ day: c.day ?? "", ...(c.what ? { what: c.what } : {}) }}
                    data-nozoom
                    className={cn(look, lift)}
                    style={style}
                  >
                    {body}
                  </Link>
                );
              return c.to === "today" ? (
                <Link
                  key={c.n}
                  to="/"
                  data-nozoom
                  className={cn(look, lift, "border-ink")}
                  style={style}
                >
                  {body}
                </Link>
              ) : (
                <Link
                  key={c.n}
                  to="/log"
                  search={{ event: c.n }}
                  data-nozoom
                  className={cn(look, lift)}
                  style={style}
                >
                  {body}
                </Link>
              );
            })}
            {kids.more > 0 && (
              <Link
                to="/log"
                search={{ event: kids.items[kids.items.length - 1]?.n ?? 0 }}
                data-nozoom
                className="rise-in absolute flex items-center rounded-md border border-dashed border-line-strong px-3 font-mono text-data-sm text-subtle hover:bg-surface hover:text-ink"
                style={{
                  left: CHILD_X,
                  top: kids.moreY,
                  width: CHILD_W,
                  height: CHILD_H,
                  animationDelay: "160ms",
                }}
              >
                + {kids.more.toLocaleString("en-GB")} more · see them in the log
              </Link>
            )}
          </Fragment>
        )}
      </div>

      {/* ---- controls that float above the map ---- */}
      {full && (
        <Fragment>
          <nav
            data-nozoom
            aria-label="Where you are on the map"
            className="absolute top-3 left-3 flex max-w-[calc(100%-11rem)] cursor-default items-center gap-1 rounded-full border border-line bg-surface py-1 pr-3 pl-1 text-caption shadow-elev-3"
          >
            {crumbs.map((c, i) => (
              <Fragment key={`${c.label}-${i}`}>
                {i > 0 && <span className="text-ghost">›</span>}
                {c.to && i < crumbs.length - 1 ? (
                  <button
                    type="button"
                    onClick={() => c.to && onFocus(c.to)}
                    className="rounded-full px-2 py-1 font-semibold text-subtle hover:bg-inset hover:text-ink"
                  >
                    {c.label}
                  </button>
                ) : (
                  <span className="truncate px-2 py-1 font-semibold text-ink">{c.label}</span>
                )}
              </Fragment>
            ))}
          </nav>

          {showJump && jumpFlags.length > 0 && (
            <div
              data-nozoom
              className="absolute top-3 right-3 flex cursor-default items-center gap-1 rounded-full border border-line bg-surface p-1 shadow-elev-3"
            >
              <span className="pr-1 pl-2 text-caption text-subtle">Jump to</span>
              {jumpFlags.map((f) => (
                <Tip key={f.id} label={`${f.label}: ${f.title}`}>
                  <button
                    type="button"
                    aria-label={`Jump to ${f.label}: ${f.title}`}
                    aria-pressed={flagFocus === f.id}
                    onClick={() => onFocus({ kind: "flag", id: f.id })}
                    className={cn(
                      "flex size-8 items-center justify-center rounded-full border border-transparent hover:bg-flag-bg",
                      flagFocus === f.id && "border-flag-border bg-flag-bg",
                    )}
                  >
                    <Glyph name={f.glyph} size={20} />
                  </button>
                </Tip>
              ))}
            </div>
          )}

          <div
            data-nozoom
            className="absolute bottom-3 left-3 flex cursor-default items-center gap-2"
          >
            <div className="flex items-center rounded-full border border-line bg-surface p-1 shadow-elev-3">
              {(
                [
                  ["Zoom out", "−", () => zoomBy(1 / 1.35)],
                  ["Zoom in", "+", () => zoomBy(1.35)],
                ] as const
              ).map(([label, sign, fn]) => (
                <Tip key={label} label={label}>
                  <button
                    type="button"
                    aria-label={label}
                    onClick={fn}
                    className="flex size-8 items-center justify-center rounded-full text-title font-normal text-ink hover:bg-inset"
                  >
                    {sign}
                  </button>
                </Tip>
              ))}
              <span className="w-11 text-center font-mono text-data-sm text-subtle">
                {Math.round(view.k * 100)}%
              </span>
              <button
                type="button"
                onClick={() => onFocus({ kind: "all" })}
                disabled={focus.kind === "all" && wholeVisible}
                className="h-8 rounded-full px-3 text-caption font-semibold text-ink hover:bg-inset disabled:text-ghost"
              >
                {whole}
              </button>
            </div>
            {homeFlag && flagFocus !== homeFlag && (
              <button
                type="button"
                onClick={() => onFocus({ kind: "flag", id: homeFlag })}
                className="h-10 rounded-full border border-flag-border bg-flag-bg px-4 text-caption font-semibold text-flag shadow-elev-3"
              >
                Back to the flag
              </button>
            )}
            {flagFocus && (
              <button
                type="button"
                onClick={() => setRun((r) => r + 1)}
                className="flex h-10 items-center gap-2 rounded-full border border-line bg-surface px-4 text-caption font-semibold text-ink shadow-elev-3 hover:bg-inset"
              >
                <span className="size-2 rounded-full border-2 border-coral" aria-hidden="true" />
                Follow the path again
              </button>
            )}
          </div>

          {/* overview map */}
          <div
            data-nozoom
            aria-hidden="true"
            className={cn(
              "absolute right-3 bottom-3 hidden cursor-default overflow-hidden rounded-sm border border-line bg-surface shadow-elev-3 transition-opacity duration-200 sm:block",
              wholeVisible && "opacity-0",
            )}
            style={{ width: MAP_W * mini + 8, height: MAP_H * mini + 8 }}
          >
            <svg
              width={MAP_W * mini}
              height={MAP_H * mini}
              viewBox={`0 0 ${MAP_W} ${MAP_H}`}
              className="m-1"
            >
              {nodes.map(
                (n) =>
                  n.shape === "box" && (
                    <rect
                      key={n.id}
                      x={n.x}
                      y={n.y}
                      width={n.w}
                      height={n.h}
                      rx={12}
                      fill={
                        n.state === "flagged" || n.state === "missing"
                          ? "var(--coral)"
                          : n.state === "conf"
                            ? "var(--violet)"
                            : "var(--line-strong)"
                      }
                    />
                  ),
              )}
              <rect
                x={Math.max(0, -view.x / view.k)}
                y={Math.max(0, -view.y / view.k)}
                width={Math.min(MAP_W, size.w / view.k)}
                height={Math.min(MAP_H, size.h / view.k)}
                rx={16}
                fill="rgb(30 29 36 / 0.05)"
                stroke="var(--ink)"
                strokeWidth={8}
              />
            </svg>
          </div>
        </Fragment>
      )}
    </div>
  );
}
