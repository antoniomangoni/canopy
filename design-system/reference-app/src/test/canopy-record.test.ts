import { describe, expect, it } from "vitest";

import { FLAGS, flagEvent } from "@/lib/canopy/flags";
import { getMap } from "@/lib/canopy/map";
import { getRecord, summarise, TOTAL_EVENTS, verifyChain } from "@/lib/canopy/record";

describe("the café record", () => {
  const record = getRecord();

  it("holds 1,204 events in time order", () => {
    expect(record).toHaveLength(TOTAL_EVENTS);
    expect(record.every((e, i) => e.n === i + 1 && (i === 0 || e.t >= (record[i - 1]?.t ?? 0)))).toBe(true);
  });

  it("is hash-chained: intact as written, broken when a row is changed", () => {
    expect(verifyChain(record)).toEqual({ intact: true });
    const tampered = record.map((e) => (e.n === 600 ? { ...e, summary: "Paid Beanco €1" } : e));
    expect(verifyChain(tampered)).toEqual({ intact: false, brokenAt: 600 });
  });

  it("raises exactly the three flags, each a rule on a recorded event", () => {
    expect(summarise(record).flagged).toBe(3);
    expect(FLAGS.map((f) => flagEvent(f)?.rule)).toEqual(["not-cleared", "promise-kept", "no-input"]);
    expect(FLAGS.map((f) => flagEvent(f)?.time.slice(0, 5))).toEqual(["10:14", "09:00", "08:02"]);
  });

  it("no source: the NewCo payment links to nothing", () => {
    expect(record.find((e) => e.rule === "no-input")?.links).toEqual([]);
  });

  it("only links back to earlier events", () => {
    expect(record.every((e) => e.links.every((n) => n < e.n))).toBe(true);
  });

  it("clear + flagged + to look at adds up to the total", () => {
    const s = summarise(record);
    expect(s.clear + s.flagged + s.toLookAt).toBe(s.total);
    expect(s.toLookAt).toBe(2);
  });

  it("the map counts match the record", () => {
    const label = (id: string) => getMap().nodes.find((n) => n.id === id)?.label;
    expect(label("ord-orders")).toBe("412 orders taken");
    expect(label("inv-checks")).toBe("96 stock checks");
    expect(label("fin-invoices")).toBe("57 invoices paid");
  });
});
