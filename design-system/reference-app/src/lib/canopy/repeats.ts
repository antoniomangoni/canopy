import { flagForRule, getWeekFlags, type Flag, type WeekFlag } from "./flags";
import type { RuleId } from "./record";

// An issue repeats when the same kind of flag is raised on the same function two or
// more times in the week. Ticking an occurrence as fine does not stop it counting:
// several "fine" misses in a week are the pattern worth a look.
export const REPEAT_MIN = 2;

export interface Repeat {
  key: string;
  rule: RuleId;
  by: string;
  /** Newest first. */
  occurrences: WeekFlag[];
}

export function findRepeats(flags: readonly WeekFlag[], min = REPEAT_MIN): Repeat[] {
  const groups = new Map<string, Repeat>();
  for (const f of flags) {
    const key = `${f.rule}:${f.by}`;
    const g = groups.get(key) ?? { key, rule: f.rule, by: f.by, occurrences: [] };
    g.occurrences.push(f);
    groups.set(key, g);
  }
  return [...groups.values()]
    .filter((g) => g.occurrences.length >= min)
    .map((g) => ({
      ...g,
      occurrences: g.occurrences.slice().sort((a, b) => b.day - a.day || b.n - a.n),
    }))
    .sort((a, b) => b.occurrences.length - a.occurrences.length);
}

let cached: Repeat[] | null = null;
export function getRepeats(): readonly Repeat[] {
  cached ??= findRepeats(getWeekFlags());
  return cached;
}
/** The repeat today's flag belongs to, if what it flags has happened before this week. */
export const repeatForFlag = (flag: Flag): Repeat | null =>
  getRepeats().find((r) => r.rule === flag.rule && r.by === flag.by) ?? null;

const WHAT: Record<RuleId, (by: string) => string> = {
  "promise-kept": (by) => `${by} promised a delivery time and missed it`,
  "no-input": (by) => `${by} paid someone when nothing on record asked for it`,
  "not-cleared": (by) => `${by} sent confidential information to someone not cleared for it`,
};
/** What keeps happening, in plain words. */
export const repeatWhat = (r: Pick<Repeat, "rule" | "by">) => WHAT[r.rule](r.by);
export const repeatFlag = (r: Pick<Repeat, "rule">): Flag | null => flagForRule(r.rule);
