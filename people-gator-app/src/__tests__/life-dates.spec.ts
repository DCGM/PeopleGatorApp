import { describe, expect, it } from 'vitest'

import {
  formatLifeDate,
  lifeDatesError,
  lifeDatePrecision,
  lifeSpan,
  normalizeLifeDateInput,
  parseIsoDate,
  parseLifeDate,
  truncateLifeDate,
} from '@/lib/life-dates'

describe('life dates', () => {
  it('summarizes full, partial and unknown life spans', () => {
    expect(lifeSpan('1890-03-14', '1962-11-02')).toBe('1890–1962')
    expect(lifeSpan('1948-06-01', null)).toBe('b. 1948')
    expect(lifeSpan(undefined, '1931-05-20')).toBe('d. 1931')
    expect(lifeSpan(null, null)).toBe('')
    expect(lifeSpan('0950-01-01', '1010-01-01')).toBe('950–1010')
    expect(lifeSpan('1868', '1921-07')).toBe('1868–1921')
  })

  it('accepts only real calendar dates', () => {
    expect(parseIsoDate('1890-03-14')).toBe('1890-03-14')
    expect(parseIsoDate('1900-02-29')).toBeUndefined()
    expect(parseIsoDate('1890-3-14')).toBeUndefined()
    expect(parseIsoDate('1890-03-14T00:00:00Z')).toBeUndefined()
    expect(parseIsoDate(['1890-03-14'])).toBeUndefined()
  })

  it('formats without shifting the calendar day', () => {
    expect(formatLifeDate('1890-03-14')).toContain('1890')
    expect(formatLifeDate('1890-03-14')).toMatch(/14/)
  })

  it('reads and formats a year, month or day at its precision (#213)', () => {
    expect(['1890', '1890-05', '1890-05-03'].map(parseLifeDate)).toEqual([
      '1890',
      '1890-05',
      '1890-05-03',
    ])
    for (const value of ['0000', '1890-00', '1890-13', '1890-02-30', '189', '1890-5', 1890])
      expect(parseLifeDate(value)).toBeUndefined()
    expect(['1890', '1890-05', '1890-05-03'].map(lifeDatePrecision)).toEqual([9, 10, 11])
    expect(truncateLifeDate('1890-05-03', 10)).toBe('1890-05')
    expect(truncateLifeDate('1890-05-03', 9)).toBe('1890')
    expect(formatLifeDate('1890')).toBe('1890')
    expect(formatLifeDate('0800')).toBe('800')
    expect(formatLifeDate('1890-05')).toMatch(/1890/)
    expect(formatLifeDate('1890-05')).not.toMatch(/\b1\b/)
    expect(formatLifeDate('1890-05-03')).toMatch(/3/)
  })

  it('rejects death before birth', () => {
    expect(lifeDatesError('1900-01-02', '1900-01-01')).toBe(
      'Death date must not be before birth date.',
    )
    expect(lifeDatesError('1900-01-01', '1900-01-01')).toBeUndefined()
    expect(lifeDatesError('', '1900-01-01')).toBeUndefined()
    expect(lifeDatesError('1900-13-01', '')).toBe('Enter a date as YYYY, YYYY-MM or YYYY-MM-DD.')
  })

  it('compares a death year or month with the birth it may contain', () => {
    expect(lifeDatesError('1890-05-03', '1890')).toBeUndefined()
    expect(lifeDatesError('1890-05-03', '1890-05')).toBeUndefined()
    expect(lifeDatesError('1890', '1890-01-01')).toBeUndefined()
    expect(lifeDatesError('1890-05-03', '1890-04')).toBe(
      'Death date must not be before birth date.',
    )
    expect(lifeDatesError('1890', '1889-12-31')).toBe('Death date must not be before birth date.')
  })

  it('keeps a year or month as typed and rejects other inputs', () => {
    expect(normalizeLifeDateInput(' 1890 ')).toBe('1890')
    expect(normalizeLifeDateInput('800')).toBe('0800')
    expect(normalizeLifeDateInput('1')).toBe('0001')
    expect(normalizeLifeDateInput('1890-03')).toBe('1890-03')
    expect(normalizeLifeDateInput('1890-03-14')).toBe('1890-03-14')
    expect(normalizeLifeDateInput('')).toBe('')
    for (const input of ['0', '1890-13', '1890-03-', '-03-14', '1890-02-30', '14.3.1890', '18900'])
      expect(normalizeLifeDateInput(input)).toBeUndefined()
  })
})
