import type { Day, Month } from './types'

export const MONTHS = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
export const DAYS = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu']
const PASARAN = ['Legi', 'Pahing', 'Pon', 'Wage', 'Kliwon']

const two = (n: number) => String(n).padStart(2, '0')
const utc = (d: Day) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10))

export const dayOf = (m: Month, d: number): Day => `${m}-${two(Math.min(d, monthLength(m)))}`
export const monthOf = (d: Day): Month => d.slice(0, 7)
export const dateNumber = (d: Day): number => +d.slice(8, 10)

/** Hari ini menurut jam perangkat. */
export function today(now = new Date()): Day {
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`
}

export function addMonths(m: Month, n: number): Month {
  const i = +m.slice(0, 4) * 12 + (+m.slice(5, 7) - 1) + n
  return `${Math.floor(i / 12)}-${two((i % 12) + 1)}`
}

export function addDays(d: Day, n: number): Day {
  return new Date(utc(d) + n * 86_400_000).toISOString().slice(0, 10)
}

export const monthsBetween = (a: Month, b: Month): number =>
  (+b.slice(0, 4) - +a.slice(0, 4)) * 12 + (+b.slice(5, 7) - +a.slice(5, 7))

export const monthLength = (m: Month): number => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7), 0)).getUTCDate()

/** 0 = Minggu. */
export const weekday = (d: Day): number => new Date(utc(d)).getUTCDay()

/** Hari pasaran Jawa. Acuan: 17 Agustus 1945 adalah Jumat Legi. */
export function pasaran(d: Day): string {
  const n = Math.round((utc(d) - Date.UTC(1945, 7, 17)) / 86_400_000)
  return PASARAN[((n % 5) + 5) % 5]!
}

export const monthName = (m: Month): string => MONTHS[+m.slice(5, 7) - 1]!
export const monthShort = (m: Month): string => monthName(m).slice(0, 3)
export const monthTitle = (m: Month): string => `${monthName(m)} ${m.slice(0, 4)}`
export const dayTitle = (d: Day): string => `${DAYS[weekday(d)]} ${pasaran(d)}, ${dateNumber(d)} ${monthName(d)}`
export const dayShort = (d: Day): string => `${dateNumber(d)} ${monthShort(d)}`
