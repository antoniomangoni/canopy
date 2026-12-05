import { useSyncExternalStore } from "react";
import type { FlagId, WeekFlag } from "./flags";

// Session-only demo state: which flags the owner ticked as fine, and who is looking.
export type Role = "owner" | "auditor";
export interface Ticked {
  by: string;
  at: string;
}
interface State {
  fine: Partial<Record<FlagId, Ticked>>;
  walked: Partial<Record<FlagId, true>>;
  role: Role;
}

const initial: State = { fine: {}, walked: {}, role: "owner" };
let state: State = initial;
const subs = new Set<() => void>();
const set = (next: State) => {
  state = next;
  subs.forEach((f) => f());
};
const subscribe = (f: () => void) => {
  subs.add(f);
  return () => {
    subs.delete(f);
  };
};

const useSel = <T,>(sel: (s: State) => T) =>
  useSyncExternalStore(
    subscribe,
    () => sel(state),
    () => sel(initial),
  );

export const useFine = () => useSel((s) => s.fine);
export const useWalked = () => useSel((s) => s.walked);
export const useRole = () => useSel((s) => s.role);

/** Earlier days were resolved at the time; today's are resolved in this session. */
export const isResolved = (
  o: Pick<WeekFlag, "flagId" | "tickedBefore">,
  fine: State["fine"],
) => (o.flagId ? !!fine[o.flagId] : o.tickedBefore);

export function markFine(id: FlagId, by = "Jacklyn") {
  const at = new Date().toTimeString().slice(0, 5);
  set({ ...state, fine: { ...state.fine, [id]: { by, at } } });
}
export function reopen(id: FlagId) {
  const fine = { ...state.fine };
  delete fine[id];
  set({ ...state, fine });
}
export function walkBack(id: FlagId) {
  set({ ...state, walked: { ...state.walked, [id]: true } });
}
export function setRole(role: Role) {
  set({ ...state, role });
}
export function resetCanopyStore() {
  set(initial);
}
