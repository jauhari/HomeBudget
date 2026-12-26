import { onScopeDispose, ref, shallowRef, watch, type Ref } from 'vue'
import { now } from '../lib/store'
import type { Bill, Category, Day, Debt, Entry, Goal, Income } from '../lib/types'

export const TABS = { kalender: 'Kalender', anggaran: 'Anggaran', rencana: 'Rencana', laporan: 'Laporan' } as const
export type Tab = keyof typeof TABS
const fromHash = location.hash.slice(1)
export const tab = ref<Tab>(fromHash in TABS ? (fromHash as Tab) : 'kalender')
export function go(t: Tab): void {
  tab.value = t
  history.replaceState(history.state, '', `#${t}`)
  scrollTo(0, 0)
}

export type Item = { kind: 'incomes'; item?: Income } | { kind: 'bills'; item?: Bill } | { kind: 'debts'; item?: Debt } | { kind: 'goals'; item?: Goal }
export type Panel =
  | { name: 'entry'; entry?: Entry; date?: Day; preset?: Partial<Entry> }
  | { name: 'import' }
  | { name: 'settings' }
  | { name: 'rules' }
  | { name: 'category'; category?: Category }
  | { name: 'item'; of: Item }
  | { name: 'script' }
  | { name: 'balance' }
  | { name: 'lean' }
/** Lembar yang terbuka; yang terakhir paling atas. */
export const panels = shallowRef<Panel[]>([])
export const show = (p: Panel): void => { panels.value = [...panels.value, p] }

/** Dialog teratas; pesan singkat ditaruh di dalamnya supaya tetap terlihat dan bisa ditekan. */
export const layers = shallowRef<HTMLElement[]>([])

export const selected = ref<Day>(now.value)
/** Tanggal yang baru dicatat, untuk sapuan warna. */
export const flashed = ref<Day | null>(null)
export function flash(d: Day): void {
  flashed.value = null
  requestAnimationFrame(() => (flashed.value = d))
}

export const calm = (): boolean => matchMedia('(prefers-reduced-motion: reduce)').matches

/** Angka yang bergulir ke nilai baru saat berubah; langsung tampil saat pertama. */
export function useTween(source: () => number, ms = 380): Ref<number> {
  const out = ref(source())
  let frame = 0
  watch(source, (to) => {
    cancelAnimationFrame(frame)
    if (calm()) { out.value = to; return }
    const from = out.value, t0 = performance.now()
    const step = (t: number) => {
      const k = Math.min(1, (t - t0) / ms)
      out.value = k === 1 ? to : from + (to - from) * (1 - (1 - k) ** 3)
      if (k < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
  })
  onScopeDispose(() => cancelAnimationFrame(frame))
  return out
}
