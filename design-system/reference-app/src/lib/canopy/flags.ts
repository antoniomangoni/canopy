import { byTag, DAYS, getWeekRecord, TODAY, type CanopyEvent, type RuleId } from "./record";

export type FlagId = "no-source" | "didnt-happen" | "confidential-broken";

export type TimelineStep = { tag: string } | { missing: string; time: string };

export interface Flag {
  id: FlagId;
  label: string;
  glyph: string;
  rule: RuleId;
  logRule: string;
  title: string;
  body: string;
  meta: string;
  by: string;
  confidential: boolean;
  why: string;
  eventTag: string;
  walkBack: string | null;
  timeline: TimelineStep[];
}

// Newest first: the order flags appear in lists.
export const FLAGS: readonly Flag[] = [
  {
    id: "confidential-broken",
    label: "Confidential broken",
    glyph: "flags/confidential-broken-light",
    rule: "not-cleared",
    logRule: "conf · not-cleared",
    title: "Your customer list went to PromoBox",
    body: "Marketing sent 142 customer emails to PromoBox. The list is confidential, and PromoBox is only cleared for open information.",
    meta: "Today 10:14 · Marketing",
    by: "Marketing",
    confidential: true,
    why: "The customer list is confidential. PromoBox is a new party and is only cleared for open information, so this should not have reached them.",
    eventTag: "promo-send",
    walkBack: null,
    timeline: [{ tag: "list-read" }, { tag: "promo-send" }],
  },
  {
    id: "didnt-happen",
    label: "Didn't happen",
    glyph: "flags/didnt-happen-light",
    rule: "promise-kept",
    logRule: "promise-kept",
    title: "Order #4127 wasn't delivered by 9:00",
    body: "Ordering promised the customer delivery by 9:00. By 9:00 no delivery was recorded.",
    meta: "Checked 09:00 · Ordering",
    by: "Ordering",
    confidential: false,
    why: "Ordering promised delivery by 9:00. Canopy checked at 9:00 and found no delivery on record for this order.",
    eventTag: "o4127-check",
    walkBack: null,
    timeline: [
      { tag: "o4127-in" },
      { tag: "o4127-confirm" },
      { tag: "o4127-commit" },
      { missing: "no delivery recorded", time: "by 09:00" },
      { tag: "o4127-check" },
    ],
  },
  {
    id: "no-source",
    label: "No source",
    glyph: "flags/no-source-light",
    rule: "no-input",
    logRule: "no-input",
    title: "Finance paid NewCo €1,840",
    body: "Nothing from outside the café asked for this. No order, invoice or email from NewCo is on record, and NewCo is a new party.",
    meta: "Today 08:02 · Finance",
    by: "Finance",
    confidential: false,
    why: "No order, invoice or email links to this payment, and NewCo has never appeared in your record before today.",
    eventTag: "newco-pay",
    walkBack: "Asked the bank to recall €1,840 from NewCo. This is on the record.",
    timeline: [{ missing: "no input found", time: "before 08:02" }, { tag: "newco-pay" }],
  },
];

export const FLAG_IDS = FLAGS.map((f) => f.id);
export const isFlagId = (v: string): v is FlagId => (FLAG_IDS as string[]).includes(v);
export function getFlag(id: FlagId): Flag {
  const f = FLAGS.find((x) => x.id === id);
  if (!f) throw new Error(`unknown flag ${id}`);
  return f;
}
export const flagEvent = (f: Flag): CanopyEvent | null => byTag(f.eventTag);
export const flagForRule = (rule: RuleId): Flag | null => FLAGS.find((f) => f.rule === rule) ?? null;

// ---- The week's flags ------------------------------------------------------------
const FUNCTIONS: Record<string, string> = {
  ord: "Ordering",
  inv: "Inventory",
  pur: "Purchasing",
  fin: "Finance",
  mkt: "Marketing",
};
/** The function an event belongs to, from the part of the café it happened in. */
export const functionOf = (e: CanopyEvent) => FUNCTIONS[e.group.split("-")[0] ?? ""] ?? e.by;

/** One flag raised on one day of the week. Today's carry the flag the owner can still tick. */
export interface WeekFlag {
  key: string;
  day: number;
  n: number;
  time: string;
  rule: RuleId;
  /** The function that did it. */
  by: string;
  summary: string;
  /** Today's open-able flag, or null for an earlier day. */
  flagId: FlagId | null;
  /** Earlier days were ticked as fine at the time; today's are ticked in the session. */
  tickedBefore: boolean;
}

let weekFlags: WeekFlag[] | null = null;
/** Every flag from Monday to today, oldest first. */
export function getWeekFlags(): readonly WeekFlag[] {
  weekFlags ??= getWeekRecord()
    .filter((e): e is CanopyEvent & { rule: RuleId } => e.rule !== null)
    .map((e) => ({
      key: `${DAYS[e.day]?.key ?? e.day}-${e.n}`,
      day: e.day,
      n: e.n,
      time: e.time.slice(0, 5),
      rule: e.rule,
      by: functionOf(e),
      summary: e.summary,
      flagId: e.day === TODAY ? (flagForRule(e.rule)?.id ?? null) : null,
      tickedBefore: e.day !== TODAY,
    }));
  return weekFlags;
}
