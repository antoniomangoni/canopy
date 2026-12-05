import { getFlag, type FlagId } from "./flags";
import { byTag, getRecord } from "./record";
import { repeatForFlag } from "./repeats";
import {
  countLabel,
  dayCounts,
  getWeek,
  GROUP_COUNT,
  weekCounts,
  type MapCounts,
} from "./week";

export type Scope = "day" | "week";

// The café map: inputs → who did it → what they did (design system section 10).
export type NodeState =
  "normal" | "input" | "system" | "commitment" | "look" | "flagged" | "missing" | "conf";
export type Shape = "box" | "seed";

export interface MapNode {
  id: string;
  col: 0 | 1 | 2 | 3;
  x: number;
  y: number;
  w: number;
  h: number;
  shape: Shape;
  state: NodeState;
  sub: string;
  label: string;
  doer: string | null;
  parent: string | null;
  flagId: FlagId | null;
  /** The box a flag is about: it carries the glyph and opens to show the issue. */
  main: boolean;
  /** Week map only: how many times this week what the box flags has happened (0 or 1 = no repeat). */
  repeat: number;
  paths: FlagId[];
  group: string | null;
  childKind: string | null;
}

export type EdgeKind = "rec" | "hot" | "look" | "judged" | "fade";
export interface MapEdge {
  id: string;
  from: string;
  to: string;
  kind: EdgeKind;
  flagId: FlagId | null;
  ramp: [number, number] | null;
}

export const COL_X = [20, 290, 540, 870] as const;
export const COL_W = [220, 170, 250, 230] as const;
export const COL_TITLES = ["Inputs · where they came from", "Who did it", "What they did"] as const;
export const NODE_H = 56;
export const ROW_PITCH = 68;
export const ROW_TOP = 56;
export const MAP_W = 1120;
export const MAP_H = ROW_TOP + 10 * ROW_PITCH + 44;

const rowY = (r: number) => ROW_TOP + r * ROW_PITCH;

interface Spec {
  id: string;
  col: 0 | 1 | 2 | 3;
  row: number;
  sub: string;
  label: string;
  state?: NodeState;
  shape?: Shape;
  doer?: string;
  parent?: string;
  flagId?: FlagId;
  main?: boolean;
  paths?: FlagId[];
  group?: string;
  childKind?: string;
  w?: number;
}

function build(scope: Scope): { nodes: MapNode[]; edges: MapEdge[] } {
  const week = scope === "week";
  const c = week ? weekCounts() : dayCounts();
  const sat = week ? " · Sat" : "";

  const specs: Spec[] = [
    // inputs
    {
      id: "in-orders",
      col: 0,
      row: 1,
      sub: "in · from customer",
      label: "Customer orders",
      state: "input",
      paths: ["didnt-happen"],
    },
    {
      id: "in-stock",
      col: 0,
      row: 3,
      sub: "in · from stock feed",
      label: "Stock feed",
      state: "input",
    },
    {
      id: "in-supplier",
      col: 0,
      row: 4.5,
      sub: "in · from supplier",
      label: "Supplier emails (Beanco)",
      state: "input",
    },
    {
      id: "in-bank",
      col: 0,
      row: 5.9,
      sub: "in · from bank",
      label: "Bank and invoices",
      state: "input",
    },
    {
      id: "seed",
      col: 0,
      row: 7,
      sub: "",
      label: "no input found",
      shape: "seed",
      flagId: "no-source",
      paths: ["no-source"],
    },
    {
      id: "in-owner",
      col: 0,
      row: 8,
      sub: "in · from you",
      label: "Newsletter schedule",
      state: "input",
    },
    {
      id: "conf-list",
      col: 0,
      row: 9.1,
      sub: "memory · customers",
      label: "Customer list",
      state: "conf",
      flagId: "confidential-broken",
      paths: ["confidential-broken"],
    },
    // who did it
    { id: "ordering", col: 1, row: 1, sub: "orders", label: "Ordering", paths: ["didnt-happen"] },
    { id: "inventory", col: 1, row: 3, sub: "stock", label: "Inventory" },
    { id: "purchasing", col: 1, row: 4.5, sub: "supplies", label: "Purchasing" },
    { id: "finance", col: 1, row: 6.5, sub: "payments", label: "Finance", paths: ["no-source"] },
    {
      id: "marketing",
      col: 1,
      row: 8.5,
      sub: "newsletters",
      label: "Marketing",
      paths: ["confidential-broken"],
    },
    // what they did
    {
      id: "ord-orders",
      col: 2,
      row: 0,
      sub: "ordering · confirm",
      label: countLabel("orders", c.orders),
      doer: "ordering",
      group: "ord-orders",
      childKind: "order.confirm",
    },
    {
      id: "ord-refunds",
      col: 2,
      row: 1,
      sub: "ordering · refund",
      label: countLabel("refundsOver", c.refundsOver),
      state: "look",
      doer: "ordering",
      group: "ord-refunds",
      childKind: "action.refund",
    },
    {
      id: "ord-delivery",
      col: 2,
      row: 2,
      sub: `note · commitment${sat}`,
      label: "Delivery by 9:00",
      state: "commitment",
      doer: "ordering",
      flagId: "didnt-happen",
      paths: ["didnt-happen"],
    },
    {
      id: "inv-checks",
      col: 2,
      row: 3,
      sub: "inventory · check",
      label: countLabel("checks", c.checks),
      doer: "inventory",
      group: "inv-checks",
      childKind: "stock.check",
    },
    {
      id: "pur-reorder",
      col: 2,
      row: 4,
      sub: "purchasing · reorder",
      label: week ? countLabel("reorders", c.reorders) : "Reordered 12 kg beans",
      doer: "purchasing",
      group: "pur-reorder",
      childKind: "action.reorder",
    },
    {
      id: "pur-prices",
      col: 2,
      row: 5,
      sub: "system · files",
      label: week ? countLabel("priceWrites", c.priceWrites) : "Rewrote price list",
      state: "system",
      doer: "purchasing",
      group: "pur-prices",
      childKind: "files.write",
    },
    {
      id: "fin-invoices",
      col: 2,
      row: 6,
      sub: "finance · pay",
      label: countLabel("invoices", c.invoices),
      doer: "finance",
      group: "fin-invoices",
      childKind: "action.pay",
    },
    {
      id: "fin-newco",
      col: 2,
      row: 7,
      sub: `finance · pay${sat}`,
      label: "Paid NewCo €1,840",
      state: "flagged",
      main: true,
      doer: "finance",
      flagId: "no-source",
      paths: ["no-source"],
    },
    {
      id: "mkt-news",
      col: 2,
      row: 8,
      sub: "marketing · email",
      label: countLabel("letters", c.letters),
      doer: "marketing",
      group: "mkt-news",
      childKind: "email.send",
    },
    {
      id: "mkt-promo",
      col: 2,
      row: 9,
      sub: `marketing · email${sat}`,
      label: "Sent customer list to PromoBox",
      state: "flagged",
      main: true,
      doer: "marketing",
      flagId: "confidential-broken",
      paths: ["confidential-broken"],
    },
    // what followed
    {
      id: "ghost-delivery",
      col: 3,
      row: 2,
      sub: `nothing recorded by 9:00${sat}`,
      label: "Not delivered",
      state: "missing",
      main: true,
      doer: "ordering",
      parent: "ord-delivery",
      flagId: "didnt-happen",
      paths: ["didnt-happen"],
      w: 220,
    },
    {
      id: "promobox",
      col: 3,
      row: 9,
      sub: "new party",
      label: "PromoBox",
      state: "flagged",
      doer: "marketing",
      parent: "mkt-promo",
      flagId: "confidential-broken",
      paths: ["confidential-broken"],
      w: 190,
    },
  ];

  const nodes: MapNode[] = specs.map((s) => ({
    id: s.id,
    col: s.col,
    x: COL_X[s.col],
    y: rowY(s.row),
    w: s.w ?? COL_W[s.col],
    h: NODE_H,
    shape: s.shape ?? "box",
    state: s.state ?? "normal",
    sub: s.sub,
    label: s.label,
    doer: s.doer ?? null,
    parent: s.parent ?? null,
    flagId: s.flagId ?? null,
    main: s.main ?? false,
    repeat:
      week && s.main && s.flagId
        ? (repeatForFlag(getFlag(s.flagId))?.occurrences.length ?? 0)
        : 0,
    paths: s.paths ?? [],
    group: s.group ?? null,
    childKind: s.childKind ?? null,
  }));

  const e = (
    from: string,
    to: string,
    kind: EdgeKind = "rec",
    flagId: FlagId | null = null,
    ramp: [number, number] | null = null,
  ): MapEdge => ({ id: `${from}>${to}`, from, to, kind, flagId, ramp });

  const edges: MapEdge[] = [
    e("in-orders", "ordering", "hot", "didnt-happen", [0, 0.45]),
    e("in-stock", "inventory"),
    e("in-stock", "purchasing", "judged"),
    e("in-supplier", "purchasing"),
    e("in-bank", "finance"),
    e("seed", "finance", "hot", "no-source", [0.1, 0.55]),
    e("in-owner", "marketing"),
    e("conf-list", "marketing", "hot", "confidential-broken", [0, 0.35]),
    e("ordering", "ord-orders"),
    e("ordering", "ord-refunds", "look"),
    e("ordering", "ord-delivery", "hot", "didnt-happen", [0.45, 1]),
    e("ord-delivery", "ghost-delivery", "fade", "didnt-happen"),
    e("inventory", "inv-checks"),
    e("purchasing", "pur-reorder"),
    e("purchasing", "pur-prices"),
    e("finance", "fin-invoices"),
    e("finance", "fin-newco", "hot", "no-source", [0.55, 1]),
    e("marketing", "mkt-news"),
    e("marketing", "mkt-promo", "hot", "confidential-broken", [0.35, 0.7]),
    e("mkt-promo", "promobox", "hot", "confidential-broken", [0.7, 1]),
  ];
  return { nodes, edges };
}

const cache: Partial<Record<Scope, { nodes: MapNode[]; edges: MapEdge[] }>> = {};
export function getMap(scope: Scope = "day") {
  return (cache[scope] ??= build(scope));
}

export interface ChildItem {
  n: number;
  sub: string;
  label: string;
  /** Where the row leads: its event in the log, the Today screen, that day's record, or nowhere. */
  to: "log" | "today" | "day" | null;
  /** For a day row: the day and the count it opens the record on. */
  day?: string;
  what?: keyof MapCounts;
}
/** The newest single actions behind a grouped node, plus how many more there are. */
export function childrenOf(node: MapNode, limit = 5): { items: ChildItem[]; more: number } {
  if (!node.group || !node.childKind) return { items: [], more: 0 };
  const all = getRecord().filter((ev) => ev.group === node.group && ev.kind === node.childKind);
  const items = all
    .slice(-limit)
    .reverse()
    .map((ev) => ({
      n: ev.n,
      sub: `${ev.time.slice(0, 5)} · #${ev.n}`,
      label: ev.summary,
      to: "log" as const,
    }));
  return { items, more: Math.max(0, all.length - items.length) };
}

/** On the week map a grouped box opens into its days, newest first. */
export function weekChildrenOf(node: MapNode): { items: ChildItem[]; more: number } {
  const key = node.group ? GROUP_COUNT[node.group] : undefined;
  if (!key) return { items: [], more: 0 };
  const items = getWeek()
    .filter((d) => !d.upcoming)
    .map((d, i) => ({
      n: i,
      sub: d.today ? `${d.label} · today` : d.label,
      label: countLabel(key, d.counts[key]),
      ...(d.today
        ? { to: "today" as const }
        : d.counts[key] > 0
          ? { to: "day" as const, day: d.key, what: key }
          : { to: null }),
    }))
    .reverse();
  return { items, more: 0 };
}

export const judgedEventNumber = () => byTag("reorder-beans")?.n ?? 0;
