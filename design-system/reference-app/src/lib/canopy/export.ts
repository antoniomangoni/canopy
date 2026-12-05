import { DAYS, getRecord, getWeekRecord, TODAY, verifyChain } from "./record";

// Browser-only: called from a click handler.
export function downloadRecord(day: number | "all" = TODAY) {
  const events = day === "all" ? getWeekRecord() : getRecord(day);
  const date = (i: number) => DAYS[i]?.date ?? "";
  const name = day === "all" ? `${date(0)}-to-${date(TODAY)}` : date(day);
  const body = {
    record:
      day === "all"
        ? `Linden Café · ${DAYS[0]?.label} to ${DAYS[TODAY]?.label} 2026`
        : `Linden Café · ${DAYS[day]?.label} 2026`,
    exported_at: new Date().toISOString(),
    chain: verifyChain(events),
    hash: "fnv1a-32 over prev|n|time|by|kind|summary",
    events: events.map(({ t: _t, tag: _tag, group: _group, day: d, ...rest }) => ({
      date: date(d),
      ...rest,
    })),
  };
  const blob = new Blob([JSON.stringify(body, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `canopy-record-${name}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
  return events.length;
}
