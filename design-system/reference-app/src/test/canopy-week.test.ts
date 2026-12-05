import { describe, expect, it } from "vitest";

import { getMap } from "@/lib/canopy/map";
import { getWeekFlags, type WeekFlag } from "@/lib/canopy/flags";
import { GENESIS, getWeekRecord, TOTAL_EVENTS, verifyChain } from "@/lib/canopy/record";
import { findRepeats, getRepeats } from "@/lib/canopy/repeats";
import {
  COUNT_KEYS,
  countLabel,
  dayCounts,
  getDayHours,
  getWeek,
  summariseWeek,
  weekCounts,
} from "@/lib/canopy/week";

describe("the week", () => {
  it("counts today from the day's own record", () => {
    const today = getWeek().find((d) => d.today);
    expect(today?.counts).toEqual(dayCounts());
    expect(today?.actions).toBe(TOTAL_EVENTS);
  });

  it("adds up to its days", () => {
    const days = getWeek();
    const total = weekCounts();
    for (const k of COUNT_KEYS) expect(total[k]).toBe(days.reduce((a, d) => a + d.counts[k], 0));
    expect(summariseWeek().actions).toBe(days.reduce((a, d) => a + d.actions, 0));
  });

  it("shows the week's totals on the week map and the day's on Today", () => {
    const label = (scope: "day" | "week") =>
      getMap(scope).nodes.find((n) => n.id === "ord-orders")?.label;
    expect(label("week")).toBe(countLabel("orders", weekCounts().orders));
    expect(label("day")).toBe(countLabel("orders", dayCounts().orders));
  });
});

describe("today by the hour", () => {
  it("places every flag of the day in the hour it was raised", () => {
    const hours = getDayHours();
    const today = getWeek().find((d) => d.today);
    expect(hours.reduce((a, h) => a + h.flags.length, 0)).toBe(today?.flags);
    expect(hours.map((h) => [h.label, h.flags.length]).filter(([, n]) => n)).toEqual([
      ["08:00", 1],
      ["09:00", 1],
      ["10:00", 1],
    ]);
    for (const h of hours) for (const f of h.flags) expect(f.time.slice(0, 2)).toBe(h.label.slice(0, 2));
  });
});

describe("issues that keep happening", () => {
  const flag = (day: number, rule: WeekFlag["rule"], by: string, tickedBefore = true): WeekFlag => ({
    key: `${day}-${rule}-${by}`,
    day,
    n: 1,
    time: "09:00",
    rule,
    by,
    summary: "",
    flagId: null,
    tickedBefore,
  });

  it("is a repeat when the same kind of issue comes from the same function twice or more", () => {
    const found = findRepeats([
      flag(1, "promise-kept", "Ordering"),
      flag(3, "promise-kept", "Ordering"),
      flag(3, "no-input", "Finance"),
    ]);
    expect(found).toHaveLength(1);
    expect(found[0]?.by).toBe("Ordering");
    expect(found[0]?.occurrences.map((o) => o.day)).toEqual([3, 1]);
  });

  it("still counts occurrences that were ticked as fine", () => {
    const found = findRepeats([
      flag(1, "promise-kept", "Ordering", true),
      flag(3, "promise-kept", "Ordering", true),
      flag(5, "promise-kept", "Ordering", false),
    ]);
    expect(found[0]?.occurrences).toHaveLength(3);
  });

  it("does not group the same kind of issue from different functions", () => {
    expect(
      findRepeats([flag(1, "not-cleared", "Marketing"), flag(2, "not-cleared", "Purchasing")]),
    ).toEqual([]);
  });

  it("finds this week's repeats in the record and marks them on the week map only", () => {
    const repeats = getRepeats();
    expect(repeats.map((r) => [r.by, r.occurrences.length])).toEqual([
      ["Ordering", 3],
      ["Finance", 2],
    ]);
    const main = (scope: "day" | "week") =>
      getMap(scope).nodes.find((n) => n.main && n.flagId === "didnt-happen")?.repeat;
    expect(main("week")).toBe(3);
    expect(main("day")).toBe(0);
  });
});

describe("the week's record", () => {
  it("is one unbroken chain from Monday to today", () => {
    const whole = getWeekRecord();
    expect(verifyChain(whole, GENESIS)).toEqual({ intact: true });
    expect(whole).toHaveLength(getWeek().reduce((a, d) => a + d.actions, 0));
  });

  it("counts each day's flags from that day's record", () => {
    for (const d of getWeek().filter((x) => !x.upcoming))
      expect(d.flags).toBe(getWeekFlags().filter((f) => f.day === d.index).length);
  });
});
