import { getWeekFlags, type WeekFlag } from "./flags";
import { DAYS, getRecord, TODAY, type CanopyEvent } from "./record";

// The week so far at the café. Every day is counted from that day's own record, so the
// week map, the day ribbon, the record and Today always agree.
export interface MapCounts {
  orders: number;
  refundsOver: number;
  checks: number;
  reorders: number;
  priceWrites: number;
  invoices: number;
  letters: number;
}
export const COUNT_KEYS = [
  "orders",
  "refundsOver",
  "checks",
  "reorders",
  "priceWrites",
  "invoices",
  "letters",
] as const satisfies ReadonlyArray<keyof MapCounts>;

/** Which count a grouped box on the map stands for. */
export const GROUP_COUNT: Record<string, keyof MapCounts> = {
  "ord-orders": "orders",
  "ord-refunds": "refundsOver",
  "inv-checks": "checks",
  "pur-reorder": "reorders",
  "pur-prices": "priceWrites",
  "fin-invoices": "invoices",
  "mkt-news": "letters",
};
const one: Record<keyof MapCounts, string> = {
  orders: "order taken",
  refundsOver: "refund over limit",
  checks: "stock check",
  reorders: "bean reorder",
  priceWrites: "price list rewrite",
  invoices: "invoice paid",
  letters: "newsletter sent",
};
const many: Record<keyof MapCounts, string> = {
  orders: "orders taken",
  refundsOver: "refunds over limit",
  checks: "stock checks",
  reorders: "bean reorders",
  priceWrites: "price list rewrites",
  invoices: "invoices paid",
  letters: "newsletters sent",
};
export const countName = (key: keyof MapCounts) => many[key];
export const countLabel = (key: keyof MapCounts, n: number) =>
  n === 0 ? `No ${many[key]}` : `${n.toLocaleString("en-GB")} ${n === 1 ? one[key] : many[key]}`;

const zero: MapCounts = {
  orders: 0,
  refundsOver: 0,
  checks: 0,
  reorders: 0,
  priceWrites: 0,
  invoices: 0,
  letters: 0,
};
/** Which events each count on the map stands for. */
export const COUNTED: Record<keyof MapCounts, (e: CanopyEvent) => boolean> = {
  orders: (e) => e.kind === "order.confirm",
  refundsOver: (e) => e.kind === "action.refund" && e.judged,
  checks: (e) => e.kind === "stock.check",
  reorders: (e) => e.group === "pur-reorder" && e.kind === "action.reorder",
  priceWrites: (e) => e.group === "pur-prices" && e.kind === "files.write",
  invoices: (e) => e.kind === "action.pay" && !e.rule,
  letters: (e) => e.group === "mkt-news",
};

const counted: MapCounts[] = [];
export function dayCounts(day: number = TODAY): MapCounts {
  const hit = counted[day];
  if (hit) return hit;
  const rec = getRecord(day);
  const out = { ...zero };
  for (const k of COUNT_KEYS) out[k] = rec.filter(COUNTED[k]).length;
  counted[day] = out;
  return out;
}

export interface WeekDay {
  /** Index into DAYS. */
  index: number;
  key: string;
  /** "Mon 30 Nov" */
  label: string;
  short: string;
  today: boolean;
  upcoming: boolean;
  actions: number;
  /** Flags raised that day, and how many of them were ticked as fine before today. */
  flags: number;
  ticked: number;
  counts: MapCounts;
}

let week: WeekDay[] | null = null;
export function getWeek(): readonly WeekDay[] {
  if (week) return week;
  week = DAYS.map((d, index) => {
    const base = { index, key: d.key, label: d.label, short: d.short, today: index === TODAY };
    if (index > TODAY)
      return { ...base, upcoming: true, actions: 0, flags: 0, ticked: 0, counts: zero };
    const rec = getRecord(index);
    const flags = rec.filter((e) => e.rule).length;
    return {
      ...base,
      upcoming: false,
      actions: rec.length,
      flags,
      ticked: index === TODAY ? 0 : flags,
      counts: dayCounts(index),
    };
  });
  return week;
}

export function weekCounts(): MapCounts {
  const out = { ...zero };
  for (const d of getWeek()) for (const k of COUNT_KEYS) out[k] += d.counts[k];
  return out;
}

export interface WeekSummary {
  actions: number;
  flags: number;
  ticked: number;
  days: number;
}
export function summariseWeek(): WeekSummary {
  const days = getWeek().filter((d) => !d.upcoming);
  const sum = (f: (d: WeekDay) => number) => days.reduce((a, d) => a + f(d), 0);
  return {
    actions: sum((d) => d.actions),
    flags: sum((d) => d.flags),
    ticked: sum((d) => d.ticked),
    days: days.length,
  };
}

export interface HourSlot {
  hour: number;
  /** "08:00" */
  label: string;
  /** The flags raised in that hour, oldest first. */
  flags: WeekFlag[];
}
/** One day by the hour, from its first event to its last: the day's own dashboard. */
export function getDayHours(day: number = TODAY): HourSlot[] {
  const rec = getRecord(day);
  const hourOf = (time: string) => Number(time.slice(0, 2));
  const from = hourOf(rec[0]?.time ?? "00");
  const to = hourOf(rec[rec.length - 1]?.time ?? "00");
  const flags = getWeekFlags().filter((f) => f.day === day);
  return Array.from({ length: to - from + 1 }, (_, i) => {
    const hour = from + i;
    return {
      hour,
      label: `${String(hour).padStart(2, "0")}:00`,
      flags: flags.filter((f) => hourOf(f.time) === hour),
    };
  });
}
