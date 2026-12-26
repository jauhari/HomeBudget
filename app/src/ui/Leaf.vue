<script setup lang="ts">
// Satu lembar kalender dinding.
import { computed } from 'vue'
import { dayOf, DAYS, monthLength, weekday } from '../lib/dates'
import { brief } from '../lib/money'
import { billPaid, byDay, need, now, salaries } from '../lib/store'
import type { Month } from '../lib/types'
import { flashed, selected } from './state'

const props = defineProps<{ month: Month }>()

// Tiga goresan supaya lingkaran pulpen tidak terlihat dicap.
const RINGS = [
  'M31 5C18 1 5 9 5 23s11 21 24 19 17-17 13-27S22 1 11 9',
  'M17 6C6 11 3 25 10 35s24 11 31 0 2-27-11-31S9 8 7 19',
  'M36 9C27 0 11 3 6 15s1 27 15 28 24-11 22-25S29 2 16 5',
]
const STRIKES = ['M7 39C17 31 27 20 42 8', 'M8 36C20 30 31 19 40 6', 'M6 37C18 28 30 22 43 11']

const cells = computed(() => {
  const m = props.month
  return Array.from({ length: monthLength(m) }, (_, i) => {
    const day = dayOf(m, i + 1)
    let out = 0, inn = 0
    for (const e of byDay.value.get(day) ?? []) if (e.type === 'expense') out += e.amount; else inn += e.amount
    const bills = need.value.bills.filter((b) => dayOf(m, b.day) === day)
    const paid = bills.filter((b) => billPaid(b, m)).length
    const payday = salaries.value.some((x) => dayOf(m, x.day) === day)
    const label = bills.length ? `Tagihan ${bills.map((b) => b.name).join(', ')}${paid === bills.length ? ', lunas' : ''}` : ''
    return { day, n: i + 1, out, inn, payday, ring: bills.length > 0, struck: bills.length > 0 && paid === bills.length, label, red: weekday(day) === 0, style: i % 3 }
  })
})
const lead = computed(() => weekday(dayOf(props.month, 1)))

function arrow(e: KeyboardEvent): void {
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key]
  if (!step) return
  e.preventDefault()
  const cur = cells.value.findIndex((c) => c.day === selected.value)
  const next = cells.value[Math.max(0, Math.min(cells.value.length - 1, cur + step))]!
  selected.value = next.day
  ;(e.currentTarget as HTMLElement).querySelector<HTMLElement>(`[data-day="${next.day}"]`)?.focus()
}
</script>

<template>
  <div class="leaf">
    <div class="week" aria-hidden="true"><span v-for="(d, i) in DAYS" :key="d" :class="{ red: i === 0 }">{{ d.slice(0, 3) }}</span></div>
    <div class="grid" @keydown="arrow">
      <button
        v-for="(c, i) in cells" :key="c.day" type="button" :data-day="c.day" :aria-pressed="c.day === selected" :aria-current="c.day === now ? 'date' : undefined"
        :tabindex="c.day === selected || (i === 0 && !selected.startsWith(month)) ? 0 : -1"
        :style="i === 0 ? { gridColumnStart: lead + 1 } : undefined" :class="{ red: c.red, today: c.day === now, future: c.day > now, flash: flashed === c.day }" @click="selected = c.day"
      >
        <span class="date">
          <svg v-if="c.ring" viewBox="0 0 48 48" aria-hidden="true" :class="{ struck: c.struck }"><path :d="RINGS[c.style]" /><path class="strike" pathLength="1" :d="STRIKES[c.style]" /></svg>
          <b>{{ c.n }}</b>
        </span>
        <small v-if="c.inn" class="in">+{{ brief(c.inn) }}</small>
        <small v-if="c.out || !c.inn">{{ c.out ? brief(c.out) : c.payday ? 'gajian' : '' }}</small>
        <span v-if="c.label" class="sr">{{ c.label }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.leaf { background: var(--paper); padding: 0 10px 12px; }
.week, .grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); }
.week { font-size: 13px; font-weight: 600; color: var(--ink-2); text-align: center; border-bottom: 1px solid var(--ink); padding-bottom: 6px; margin-bottom: 6px; }
button { position: relative; display: grid; justify-items: center; padding: 2px 0 5px; min-height: 60px; align-content: start; border-radius: 6px; }
.date { position: relative; display: grid; place-items: center; width: 40px; height: 38px; }
.date b { position: relative; font-size: 25px; line-height: 1; font-weight: 800; font-stretch: 75%; }
.red { color: var(--red); }
.future:not(.red) .date b { opacity: 0.62; }
.future.red .date b { opacity: 0.75; }
small { font-size: 11.5px; line-height: 1.2; font-weight: 500; color: var(--ink-2); font-stretch: 90%; }
button[aria-pressed='true'] { background: var(--fill); }
.in { color: var(--pen); font-weight: 650; }
.today .date { background: var(--pen-fill); color: var(--on-pen); border-radius: 8px; }
svg { position: absolute; inset: -3px -4px; width: 48px; height: 44px; fill: none; stroke: var(--pen); stroke-width: 2; stroke-linecap: round; overflow: visible; }
.today svg { inset: 0; width: 40px; height: 38px; stroke: var(--on-pen); }
.strike { stroke-dasharray: 1; stroke-dashoffset: 1; opacity: 0; transition: stroke-dashoffset 300ms var(--ease), opacity 1ms 300ms; }
.struck .strike { stroke-dashoffset: 0; opacity: 1; transition: stroke-dashoffset 300ms var(--ease), opacity 1ms; }
button::after { content: ''; position: absolute; inset: 3px 2px; background: var(--pen); opacity: 0.22; border-radius: 6px; transform: scaleX(0); transform-origin: left; pointer-events: none; }
.flash::after { animation: sweep 900ms var(--ease); }
@keyframes sweep { 0% { transform: scaleX(0); } 40%, 70% { transform: scaleX(1); opacity: 0.22; } 100% { transform: scaleX(1); opacity: 0; } }
@media (min-width: 960px) {
  .leaf { padding: 0 22px 20px; }
  button { min-height: 82px; padding-top: 6px; }
  .date { width: 48px; height: 44px; }
  .date b { font-size: 32px; }
  svg { inset: -4px -5px; width: 58px; height: 52px; }
  .today svg { inset: 0; width: 48px; height: 44px; }
  small { font-size: 13px; }
}
</style>
