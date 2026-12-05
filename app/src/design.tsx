// Bridge to the designer's files in ../design-system. Icons and glyphs are
// inlined so ink (#1E1D24) follows the text colour; accent colours stay.

import type { FlagRule } from './data'

// Only the small glyphs are inlined; logos and illustrations are loaded by URL.
const raw = import.meta.glob('../../design-system/assets/{icons,flags,verdicts}/*.svg', {
  query: '?raw', import: 'default', eager: true,
}) as Record<string, string>

const urls = import.meta.glob('../../design-system/assets/logo/*.svg', {
  query: '?url', import: 'default', eager: true,
}) as Record<string, string>

const key = (name: string) => `../../design-system/assets/${name}.svg`

export function assetUrl(name: string): string {
  return urls[key(name)]
}

/** An icon or glyph from design-system/assets, e.g. name="icons/zoom" or "flags/no-source-light". */
export function Glyph({ name, size = 20, label }: { name: string; size?: number; label?: string }) {
  const svg = raw[key(name)]
  if (!svg) return null
  const html = svg
    .replace(/#1E1D24/gi, 'currentColor')
    .replace(/\s(width|height)="[^"]*"/g, '')
    .replace(/\srole="img"/, '')
    .replace(/\saria-label="[^"]*"/, '')
    .replace('<svg', `<svg width="${size}" height="${size}" focusable="false"`)
  return (
    <span
      className="glyph"
      style={{ width: size, height: size }}
      role={label ? 'img' : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}

/** How each backend flag rule is shown (design system section 11). */
export const RULES: Record<FlagRule, {
  label: string
  glyph: string
  idea: string
  why: string
}> = {
  unsourced_action: {
    label: 'No source',
    glyph: 'flags/no-source-light',
    idea: 'Nothing came before it',
    why: 'Nothing from outside the café asked for this. No order, invoice or message on record started it.',
  },
  unfollowed_commitment: {
    label: "Didn't happen",
    glyph: 'flags/didnt-happen-light',
    idea: 'Nothing came after it',
    why: 'A rule was written down, the moment to apply it came, and nothing followed.',
  },
  disclosure: {
    label: 'Confidential broken',
    glyph: 'flags/confidential-broken-light',
    idea: 'The layer snapped',
    why: 'Confidential information reached someone who is not cleared for it.',
  },
}

// --- Formatting (design system section 13: 24-hour times, who then when) ---

const dateFmt = new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
const timeFmt = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false })

export const fmtDay = (ts: string) => dateFmt.format(new Date(ts))
export const fmtTime = (ts: string) => timeFmt.format(new Date(ts))
export const fmtWhen = (ts: string) => `${fmtDay(ts)} ${fmtTime(ts)}`
export const shortHash = (h: string | null) => (h ? h.slice(0, 6) : '—')
/** Flag titles are sentences without a final full stop. */
export const asTitle = (s: string) => s.replace(/\.\s*$/, '')
