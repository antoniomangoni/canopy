// Who is reviewing. In the prototype the reviewer is self-declared (the anon key
// carries no identity; see docs/data-contract.md, review()). The seed's owner is dana.
export const OWNER = (import.meta.env.VITE_REVIEWER as string | undefined) ?? 'dana'
