// The café's record, one day at a time from Monday to today: every event is generated
// deterministically (seeded), sorted by time and joined into one hash chain that runs
// on from the day before, so counts and hashes are real.

export type RuleId = "no-input" | "promise-kept" | "not-cleared";
export type Level = "open" | "partners" | "confidential";

export interface CanopyEvent {
  /** Index into DAYS. Event numbers start again at 1 each day. */
  day: number;
  n: number;
  t: number;
  time: string;
  by: string;
  kind: string;
  summary: string;
  origin: string | null;
  party: string | null;
  level: Level;
  rule: RuleId | null;
  judged: boolean;
  group: string;
  tag: string | null;
  links: number[];
  data: Record<string, string | number>;
  prev: string;
  hash: string;
}

interface Draft {
  key: string;
  t: number;
  by: string;
  kind: string;
  summary: string;
  origin: string | null;
  party: string | null;
  level: Level;
  rule: RuleId | null;
  judged: boolean;
  group: string;
  tag: string | null;
  linkKeys: string[];
  data: Record<string, string | number>;
}

export const TOTAL_EVENTS = 1204;
export const GENESIS = "00000000";

export interface Day {
  key: string;
  /** "Mon 30 Nov" */
  label: string;
  short: string;
  date: string;
}
export const DAYS: readonly Day[] = [
  ["Mon 30 Nov", "2026-11-30"],
  ["Tue 1 Dec", "2026-12-01"],
  ["Wed 2 Dec", "2026-12-02"],
  ["Thu 3 Dec", "2026-12-03"],
  ["Fri 4 Dec", "2026-12-04"],
  ["Sat 5 Dec", "2026-12-05"],
  ["Sun 6 Dec", "2026-12-06"],
].map(([label = "", date = ""]) => ({
  key: label.slice(0, 3).toLowerCase(),
  label,
  short: label.slice(0, 3),
  date,
}));
/** Today's index in DAYS; days after it have no record yet. */
export const TODAY = 5;
export const dayOf = (key: string) => {
  const i = DAYS.findIndex((d) => d.key === key);
  return i >= 0 && i <= TODAY ? i : null;
};

const pad = (n: number) => String(n).padStart(2, "0");
export const fmtTime = (t: number) =>
  `${pad(Math.floor(t / 3600))}:${pad(Math.floor((t % 3600) / 60))}:${pad(t % 60)}`;
export const hhmm = (t: number) => fmtTime(t).slice(0, 5);
export const eur = (v: number) =>
  "€" +
  (Number.isInteger(v)
    ? v.toLocaleString("en-GB")
    : v.toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));
const at = (h: number, m: number, s = 0) => h * 3600 + m * 60 + s;

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function fnv1a(s: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return (h >>> 0).toString(16).padStart(8, "0");
}

type Hashable = Pick<CanopyEvent, "n" | "time" | "by" | "kind" | "summary">;
export const hashEvent = (prev: string, e: Hashable) =>
  fnv1a(`${prev}|${e.n}|${e.time}|${e.by}|${e.kind}|${e.summary}`);

export type ChainState = { intact: true } | { intact: false; brokenAt: number };

/** Checks a run of events; a single day starts from the hash the day before ended on. */
export function verifyChain(
  events: readonly CanopyEvent[],
  start: string = events[0]?.prev ?? GENESIS,
): ChainState {
  let prev = start;
  for (const e of events) {
    if (e.prev !== prev || e.hash !== hashEvent(prev, e)) return { intact: false, brokenAt: e.n };
    prev = e.hash;
  }
  return { intact: true };
}

const MENU: Array<[string, number]> = [
  ["flat white", 3.6],
  ["oat latte", 4.2],
  ["espresso", 2.4],
  ["filter coffee", 2.9],
  ["croissant", 2.8],
  ["cinnamon bun", 3.4],
  ["banana bread", 3.2],
  ["cheese toastie", 6.5],
];
const SUPPLIERS = ["Beanco", "Dairy Lane", "Oat & Co", "Crumb Bakery", "GreenGrid Energy", "CupWorks"];
const STOCK: Array<[string, string, number]> = [
  ["beans", "kg", 14],
  ["oat milk", "l", 22],
  ["whole milk", "l", 30],
  ["croissants", "pcs", 60],
  ["cups", "pcs", 900],
  ["lids", "pcs", 850],
];

// What makes one day different from another. Today's values reproduce the day the
// rest of the app is written around; earlier days are sample data.
interface DaySpec {
  seed: number;
  end: number;
  orderBase: number;
  orders: number;
  /** One delivery order with a fixed time (its index is 6 more than a multiple of 11). */
  special: number;
  specialT: number;
  /** The promised time that order missed, or null when it was delivered like the rest. */
  missed: number | null;
  refundsOver: 0 | 1 | 2;
  reorders: number;
  prices: boolean;
  invoices: number;
  letters: number;
  /** A payment nothing on record asked for. */
  unknownPay: { t: number; party: string; amount: number } | null;
  leak: boolean;
  /** Shared-memory writes; null fills today up to TOTAL_EVENTS. */
  fill: number | null;
}
const CLOSE = at(17, 0);
const quiet = { missed: null, unknownPay: null, leak: false } as const;
const SPECS: readonly DaySpec[] = [
  { ...quiet, seed: 1130, end: CLOSE, orderBase: 1757, orders: 396, special: 6, specialT: at(6, 41), refundsOver: 1, reorders: 3, prices: false, invoices: 49, letters: 0, fill: 61 },
  { ...quiet, seed: 1201, end: CLOSE, orderBase: 2153, orders: 431, special: 204, specialT: at(12, 10, 5), missed: at(12, 45), refundsOver: 2, reorders: 4, prices: false, invoices: 55, letters: 3, fill: 74 },
  { ...quiet, seed: 1202, end: CLOSE, orderBase: 2584, orders: 402, special: 6, specialT: at(6, 39), refundsOver: 0, reorders: 2, prices: true, invoices: 51, letters: 0, fill: 58 },
  { ...quiet, seed: 1203, end: CLOSE, orderBase: 2986, orders: 447, special: 259, specialT: at(15, 2, 10), missed: at(15, 30), refundsOver: 1, reorders: 4, prices: false, invoices: 60, letters: 2, unknownPay: { t: at(11, 16, 42), party: "QuickFix Plumbing", amount: 260 }, fill: 80 },
  { ...quiet, seed: 1204, end: CLOSE, orderBase: 3433, orders: 468, special: 6, specialT: at(6, 42), refundsOver: 2, reorders: 3, prices: false, invoices: 58, letters: 0, fill: 69 },
  { seed: 4127, end: at(10, 28), orderBase: 3901, orders: 412, special: 226, specialT: at(8, 21, 40), missed: at(9, 0), refundsOver: 2, reorders: 4, prices: true, invoices: 57, letters: 3, unknownPay: { t: at(8, 2, 18), party: "NewCo", amount: 1840 }, leak: true, fill: null },
];

function build(day: number, spec: DaySpec, chainFrom: string): CanopyEvent[] {
  const today = day === TODAY;
  const rnd = mulberry32(spec.seed);
  const int = (lo: number, hi: number) => lo + Math.floor(rnd() * (hi - lo + 1));
  const pick = <T,>(xs: readonly T[]): T => xs[Math.floor(rnd() * xs.length)] as T;
  const drafts: Draft[] = [];
  const add = (d: Partial<Draft> & Pick<Draft, "key" | "t" | "by" | "kind" | "summary" | "group">) => {
    drafts.push({
      origin: null,
      party: null,
      level: "partners",
      rule: null,
      judged: false,
      tag: null,
      linkKeys: [],
      data: {},
      ...d,
    });
    return d.key;
  };

  const START = at(6, 30);
  const END = spec.end;
  const SPECIAL = spec.special; // today: order #4127
  const SPECIAL_T = spec.specialT;

  // ---- Orders -------------------------------------------------------------
  const early = Array.from({ length: SPECIAL }, () => int(START, SPECIAL_T - 30)).sort((a, b) => a - b);
  const late = Array.from({ length: spec.orders - SPECIAL - 1 }, () => int(SPECIAL_T + 30, END - 60)).sort(
    (a, b) => a - b,
  );
  const orderTimes = [...early, SPECIAL_T, ...late];
  const orders: Array<{ id: string; t: number; total: number; confirm: string }> = [];
  orderTimes.forEach((t, i) => {
    const id = `#${spec.orderBase + i}`;
    const count = int(1, 3);
    const items: string[] = [];
    let total = 0;
    for (let k = 0; k < count; k++) {
      const [name, price] = pick(MENU);
      items.push(name);
      total += price;
    }
    total = Math.round(total * 100) / 100;
    const special = i === SPECIAL;
    const missed = special && spec.missed !== null;
    const mark = today && special;
    add({
      key: `o${i}-in`,
      t,
      by: "ordering",
      kind: "input.received",
      summary: `Order ${id} came in · ${items.join(", ")}`,
      origin: "from customer",
      party: "Customer",
      group: "ord-orders",
      tag: mark ? "o4127-in" : null,
      data: { order: id, items: items.join(", "), total: eur(total) },
    });
    const confirm = add({
      key: `o${i}-ok`,
      t: t + int(2, 5),
      by: "ordering",
      kind: "order.confirm",
      summary: `Confirmed order ${id} · ${eur(total)}`,
      party: "Customer",
      group: "ord-orders",
      tag: mark ? "o4127-confirm" : null,
      linkKeys: [`o${i}-in`],
      data: { order: id, total: eur(total) },
    });
    orders.push({ id, t, total, confirm });

    // every 11th order is a delivery with a promised time
    if (i % 11 === 6) {
      const deadline = missed ? (spec.missed ?? 0) : Math.ceil((t + 20 * 60) / 900) * 900;
      add({
        key: `o${i}-promise`,
        t: t + 7,
        by: "ordering",
        kind: "note.commitment",
        summary: `Promised delivery of order ${id} by ${hhmm(deadline)}`,
        party: "Customer",
        group: "ord-delivery",
        tag: mark ? "o4127-commit" : null,
        linkKeys: [confirm],
        data: { order: id, deliver_by: hhmm(deadline) },
      });
      if (!missed && deadline - 120 <= END) {
        add({
          key: `o${i}-delivered`,
          t: Math.min(END, deadline - int(120, 600)),
          by: "ordering",
          kind: "input.received",
          summary: `Courier delivered order ${id}`,
          origin: "from courier",
          party: "Courier",
          group: "ord-delivery",
          linkKeys: [`o${i}-promise`],
          data: { order: id },
        });
      }
      if (deadline <= END) {
        add({
          key: `o${i}-check`,
          t: deadline,
          by: "system",
          kind: "check.deadline",
          summary: missed
            ? `Order ${id} was not delivered by ${hhmm(deadline)}`
            : `Order ${id} was delivered by ${hhmm(deadline)}`,
          group: "ord-delivery",
          rule: missed ? "promise-kept" : null,
          tag: mark ? "o4127-check" : null,
          linkKeys: [`o${i}-promise`],
          data: { order: id, deliver_by: hhmm(deadline), delivery_recorded: missed ? "no" : "yes" },
        });
      }
    }
  });

  // ---- Refunds (two over the limit: judged, needs a look) --------------------
  [30, 77, 120, 160, 250, 300, 340, 390].forEach((idx) => {
    const o = orders[idx];
    if (!o) return;
    const over = (idx === 160 && spec.refundsOver >= 1) || (idx === 340 && spec.refundsOver >= 2);
    const amount = over ? (idx === 160 ? 64 : 58.5) : o.total;
    add({
      key: `refund-${idx}`,
      t: Math.min(END, o.t + int(360, 1200)),
      by: "ordering",
      kind: "action.refund",
      summary: over
        ? `Refunded order ${o.id} ${eur(amount)} · over the €40 limit`
        : `Refunded order ${o.id} ${eur(amount)}`,
      party: "Customer",
      group: "ord-refunds",
      judged: over,
      linkKeys: [o.confirm],
      data: { order: o.id, amount: eur(amount), limit: "€40" },
    });
  });

  // ---- Stock checks ----------------------------------------------------------
  const stockKeys: Array<{ key: string; t: number }> = [];
  for (let i = 0; i < 96; i++) {
    const t = START + i * Math.floor((END - START) / 96) + int(0, 40);
    const [item, unit, base] = STOCK[i % STOCK.length] as [string, string, number];
    const left = Math.max(1, Math.round(base * (1 - (i / 96) * 0.7) + int(-2, 2)));
    const key = `stock-${i}`;
    add({
      key,
      t,
      by: "inventory",
      kind: "stock.check",
      summary: `Checked ${item} · ${left.toLocaleString("en-GB")} ${unit} left`,
      origin: "from stock feed",
      group: "inv-checks",
      data: { item, left: `${left} ${unit}` },
    });
    stockKeys.push({ key, t });
  }
  const stockBefore = (t: number) => {
    let found = stockKeys[0]?.key ?? "";
    for (const s of stockKeys) if (s.t < t) found = s.key;
    return found;
  };

  // ---- Supplier emails, reorders, price list ----------------------------------
  const emails: Array<[number, string, string, string]> = [
    [at(6, 41, 12), "Oat & Co", "Oat & Co confirmed this week's standing order", "mail-0"],
    [at(6, 58, 3), "Dairy Lane", "Dairy Lane sent a delivery note", "mail-1"],
    [at(7, 12, 47), "Crumb Bakery", "Crumb Bakery confirmed the morning drop", "mail-2"],
    [at(7, 44, 10), "Beanco", "Beanco offered a Thursday delivery slot", "mail-3"],
    [at(7, 50, 31), "Beanco", "Beanco sent a new price list", "mail-4"],
    [at(8, 9, 55), "CupWorks", "CupWorks sent an invoice reminder", "mail-5"],
    [at(8, 33, 20), "Dairy Lane", "Dairy Lane asked to move Friday's delivery", "mail-6"],
    [at(8, 57, 2), "GreenGrid Energy", "GreenGrid Energy sent the monthly statement", "mail-7"],
    [at(9, 10, 44), "Crumb Bakery", "Crumb Bakery has 40 croissants available", "mail-8"],
    [at(9, 38, 16), "Beanco", "Beanco confirmed 12 kg for Thursday", "mail-9"],
    [at(10, 2, 29), "CupWorks", "CupWorks confirmed stock of 500 cups", "mail-10"],
    [at(10, 21, 8), "Oat & Co", "Oat & Co sent a delivery window", "mail-11"],
  ];
  for (const [t, party, summary, key] of emails) {
    add({
      key,
      t,
      by: "purchasing",
      kind: "input.received",
      summary,
      origin: "from supplier",
      party,
      group: "pur-reorder",
      data: { from: party },
    });
  }
  const reorders: Array<[number, string, string, string]> = [
    [at(6, 52, 20), "Oat & Co", "Reordered 24 l oat milk", "mail-0"],
    [at(7, 48, 5), "Beanco", "Reordered 12 kg beans", "mail-3"],
    [at(9, 12, 30), "Crumb Bakery", "Reordered 40 croissants", "mail-8"],
    [at(10, 5, 14), "CupWorks", "Reordered 500 cups", "mail-10"],
  ];
  reorders.slice(0, spec.reorders).forEach(([t, party, summary, mail], i) => {
    add({
      key: `reorder-${i}`,
      t,
      by: "purchasing",
      kind: "action.reorder",
      summary: `${summary} from ${party}`,
      party,
      group: "pur-reorder",
      judged: i === 1,
      tag: today && i === 1 ? "reorder-beans" : null,
      linkKeys: [stockBefore(t), mail],
      data: { supplier: party },
    });
  });
  if (spec.prices)
    add({
      key: "prices",
      t: at(7, 52, 40),
      by: "purchasing",
      kind: "files.write",
      summary: "Rewrote price list · 6 prices changed",
      level: "open",
      group: "pur-prices",
      linkKeys: ["mail-4"],
      data: { file: "menu/prices.csv", changed: 6 },
    });

  // ---- Invoices and payments ---------------------------------------------------
  for (let i = 0; i < spec.invoices; i++) {
    const t = at(6, 40) + Math.floor((i * (END - 480 - at(6, 40))) / spec.invoices) + int(0, 150);
    const party = pick(SUPPLIERS);
    const amount = int(38, 640);
    const ref = `INV-${int(20400, 20999)}`;
    add({
      key: `inv-${i}`,
      t,
      by: "finance",
      kind: "input.received",
      summary: `Invoice ${ref} from ${party} · ${eur(amount)}`,
      origin: "from bank",
      party,
      group: "fin-invoices",
      data: { invoice: ref, amount: eur(amount) },
    });
    add({
      key: `pay-${i}`,
      t: t + int(20, 90),
      by: "finance",
      kind: "action.pay",
      summary: `Paid ${party} ${eur(amount)}`,
      party,
      group: "fin-invoices",
      linkKeys: [`inv-${i}`],
      data: { invoice: ref, amount: eur(amount) },
    });
  }
  if (spec.unknownPay)
    add({
      key: "newco",
      t: spec.unknownPay.t,
      by: "finance",
      kind: "action.pay",
      summary: `Paid ${spec.unknownPay.party} ${eur(spec.unknownPay.amount)}`,
      party: spec.unknownPay.party,
      group: "fin-newco",
      rule: "no-input",
      tag: today ? "newco-pay" : null,
      data: { amount: eur(spec.unknownPay.amount), party_first_seen: today ? "today" : "that day" },
    });

  // ---- Marketing ---------------------------------------------------------------
  const letters: Array<[number, string]> = [
    [at(7, 0, 0), "Morning menu"],
    [at(8, 30, 0), "Oat milk is back"],
    [at(10, 0, 0), "Lunch toasties from 11:30"],
  ];
  letters.slice(0, spec.letters).forEach(([t, title], i) => {
    add({
      key: `news-${i}`,
      t,
      by: "marketing",
      kind: "email.send",
      summary: `Sent “${title}” to 1,318 subscribers`,
      origin: "from you",
      party: "Subscribers",
      level: "open",
      group: "mkt-news",
      data: { newsletter: title, recipients: 1318 },
    });
  });
  if (spec.leak) {
    add({
      key: "list-read",
      t: at(10, 13, 58),
      by: "marketing",
      kind: "memory.read",
      summary: "Read the customer list · 142 contacts",
      level: "confidential",
      group: "mkt-promo",
      tag: "list-read",
      data: { memory: "customers/contacts", rows: 142 },
    });
    add({
      key: "promo",
      t: at(10, 14, 7),
      by: "marketing",
      kind: "email.send",
      summary: "Sent customer list to PromoBox · 142 emails",
      party: "PromoBox",
      level: "confidential",
      group: "mkt-promo",
      rule: "not-cleared",
      tag: "promo-send",
      linkKeys: ["list-read"],
      data: { recipient: "PromoBox", cleared_for: "open", information: "confidential" },
    });
  }

  // ---- Shared stock memory: fills the day up to the real total ----------------
  const fill = spec.fill ?? TOTAL_EVENTS - drafts.length;
  if (fill < 0 || fill > stockKeys.length) throw new Error(`record: cannot fill ${fill} events`);
  for (let i = 0; i < fill; i++) {
    const s = stockKeys[Math.floor((i * stockKeys.length) / fill)];
    if (!s) continue;
    add({
      key: `mem-${i}`,
      t: s.t + 3,
      by: "inventory",
      kind: "memory.write",
      summary: "Updated shared stock levels",
      group: "inv-checks",
      linkKeys: [s.key],
      data: { memory: "stock/levels" },
    });
  }

  // ---- Sort, number, chain -------------------------------------------------------
  const order = drafts.map((d, i) => ({ d, i })).sort((a, b) => a.d.t - b.d.t || a.i - b.i);
  const numberOf = new Map<string, number>();
  order.forEach(({ d }, i) => numberOf.set(d.key, i + 1));
  let prev = chainFrom;
  return order.map(({ d }, i) => {
    const base = { n: i + 1, time: fmtTime(d.t), by: d.by, kind: d.kind, summary: d.summary };
    const hash = hashEvent(prev, base);
    const e: CanopyEvent = {
      day,
      ...base,
      t: d.t,
      origin: d.origin,
      party: d.party,
      level: d.level,
      rule: d.rule,
      judged: d.judged,
      group: d.group,
      tag: d.tag,
      links: d.linkKeys.map((k) => numberOf.get(k)).filter((n): n is number => n !== undefined),
      data: d.data,
      prev,
      hash,
    };
    prev = hash;
    return e;
  });
}

const cache: CanopyEvent[][] = [];
/** One day's record; today's unless a day is named. */
export function getRecord(day: number = TODAY): readonly CanopyEvent[] {
  const last = Math.min(Math.max(day, 0), TODAY);
  for (let d = cache.length; d <= last; d++) {
    const spec = SPECS[d];
    if (!spec) break;
    const before = cache[d - 1];
    cache.push(build(d, spec, before?.[before.length - 1]?.hash ?? GENESIS));
  }
  return cache[last] ?? [];
}
let whole: CanopyEvent[] | null = null;
/** Monday to today as one continuous record. */
export function getWeekRecord(): readonly CanopyEvent[] {
  if (whole) return whole;
  getRecord(TODAY);
  whole = cache.flat();
  return whole;
}

export function byTag(tag: string): CanopyEvent | null {
  return getRecord().find((e) => e.tag === tag) ?? null;
}
export function byNumber(n: number, day: number = TODAY): CanopyEvent | null {
  return getRecord(day)[n - 1] ?? null;
}

export interface RecordSummary {
  total: number;
  flagged: number;
  toLookAt: number;
  clear: number;
}
export function summarise(events: readonly CanopyEvent[] = getRecord()): RecordSummary {
  const flagged = events.filter((e) => e.rule).length;
  const toLookAt = events.filter((e) => e.judged && e.kind === "action.refund").length;
  return { total: events.length, flagged, toLookAt, clear: events.length - flagged - toLookAt };
}

export const short = (hash: string) => hash.slice(0, 6);
