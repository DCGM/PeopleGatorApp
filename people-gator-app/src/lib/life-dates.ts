/**
 * Calendar dates of birth and death (#123), never times. A life date is known
 * to its year, month or day (#213): `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, with the
 * matching Wikidata precision 9, 10 or 11. Range filters use full dates.
 */

const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/
const LIFE_DATE = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/

/** Wikidata time precision of a life date: year, month or day. */
export type LifeDatePrecision = 9 | 10 | 11

export const LIFE_DATE_PRECISIONS: readonly { value: LifeDatePrecision; label: string }[] = [
  { value: 9, label: 'Year' },
  { value: 10, label: 'Month' },
  { value: 11, label: 'Day' },
]

function realDate(year: number, month: number, day: number) {
  const date = new Date(Date.UTC(year, month - 1, day))
  date.setUTCFullYear(year)
  return year >= 1 && date.getUTCMonth() + 1 === month && date.getUTCDate() === day
    ? date
    : undefined
}

/** A real calendar date in `YYYY-MM-DD`, or undefined. */
export function parseIsoDate(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const parts = value.match(ISO_DATE)
  return parts && realDate(+parts[1]!, +parts[2]!, +parts[3]!) ? value : undefined
}

/** A real `YYYY`, `YYYY-MM` or `YYYY-MM-DD` life date, or undefined. */
export function parseLifeDate(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  const parts = value.match(LIFE_DATE)
  return parts && realDate(+parts[1]!, +(parts[2] ?? 1), +(parts[3] ?? 1)) ? value : undefined
}

/** The precision a life date's format implies. */
export function lifeDatePrecision(value: string): LifeDatePrecision {
  return (9 + (value.match(/-/g)?.length ?? 0)) as LifeDatePrecision
}

/** A life date shortened to a precision no finer than its own. */
export function truncateLifeDate(value: string, precision: LifeDatePrecision): string {
  return value.slice(0, { 9: 4, 10: 7, 11: 10 }[precision])
}

const year = (value: string) => String(+value.slice(0, 4))

/** Compact life span for cards: `1890–1962`, `b. 1948`, `d. 1931` or empty. */
export function lifeSpan(birth?: string | null, death?: string | null): string {
  if (birth && death) return `${year(birth)}–${year(death)}`
  if (birth) return `b. ${year(birth)}`
  if (death) return `d. ${year(death)}`
  return ''
}

/** A readable date at its precision (`1890`, `May 1890`, `3 May 1890`), in UTC. */
export function formatLifeDate(value: string): string {
  if (!parseLifeDate(value)) return value
  const precision = lifeDatePrecision(value)
  if (precision === 9) return year(value)
  const [y, m, d] = [value.slice(0, 4), value.slice(5, 7), value.slice(8, 10) || '01']
  return realDate(+y, +m, +d)!.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    ...(precision === 11 ? { day: 'numeric' } : {}),
    timeZone: 'UTC',
  })
}

/**
 * Editor input to a life date (#213): empty clears; `YYYY` (a bare year of 1–4
 * digits is padded), `YYYY-MM` and `YYYY-MM-DD` are kept at their precision.
 * Anything else is rejected (undefined) and must not be sent.
 */
export function normalizeLifeDateInput(input: string): string | undefined {
  const value = input.trim()
  if (!value) return ''
  return parseLifeDate(/^\d{1,4}$/.test(value) ? value.padStart(4, '0') : value)
}

export const LIFE_DATE_FORMAT_ERROR = 'Enter a date as YYYY, YYYY-MM or YYYY-MM-DD.'

/**
 * Death must not end before birth starts. A death known to its year or month
 * may contain the birth day, so the birth is shortened to the death's precision;
 * equal-length ISO prefixes compare as text.
 */
export function lifeDatesError(birth: string, death: string): string | undefined {
  if ((birth && !parseLifeDate(birth)) || (death && !parseLifeDate(death)))
    return LIFE_DATE_FORMAT_ERROR
  if (birth && death && death < birth.slice(0, death.length))
    return 'Death date must not be before birth date.'
  return undefined
}
