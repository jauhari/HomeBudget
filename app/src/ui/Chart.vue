<script setup lang="ts">
import { computed, ref } from 'vue'
import { brief, rupiah } from '../lib/money'

const props = defineProps<{
  label: string
  /** Garis untuk nilai harian/bulanan yang bersambung, batang untuk jumlah per bulan. */
  form: 'line' | 'bars'
  xs: string[]
  series: { name: string; color: string; values: number[] }[]
}>()
const W = 340, H = 168, L = 40, R = 8, T = 10, B = 22

const scale = computed(() => {
  const all = props.series.flatMap((s) => s.values)
  const hi = Math.max(1, ...all), lo = Math.min(0, ...all)
  const rough = (hi - lo) / 3, mag = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 2.5, 5, 10].map((k) => k * mag).find((s) => s >= rough)!
  const top = Math.ceil(hi / step) * step, bottom = Math.floor(lo / step) * step
  const ticks: number[] = []
  for (let v = bottom; v <= top + step / 2; v += step) ticks.push(v)
  return { ticks, y: (v: number) => T + ((top - v) / (top - bottom)) * (H - T - B) }
})
const n = computed(() => props.xs.length)
const slot = computed(() => (W - L - R) / n.value)
const x = (i: number) => (props.form === 'bars' ? L + slot.value * (i + 0.5) : L + ((W - L - R) * i) / Math.max(1, n.value - 1))
const barWidth = computed(() => Math.min(18, (slot.value - 6) / props.series.length - 2))
const line = (v: number[]) => v.map((y, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${scale.value.y(y).toFixed(1)}`).join('')
function bar(v: number, i: number, k: number): string {
  const w = barWidth.value, total = props.series.length * (w + 2) - 2
  const left = x(i) - total / 2 + k * (w + 2), y0 = scale.value.y(0), y1 = scale.value.y(v), r = Math.min(3, Math.abs(y0 - y1), w / 2)
  return `M${left} ${y0}V${y1 + r}q0 ${-r} ${r} ${-r}h${w - 2 * r}q${r} 0 ${r} ${r}V${y0}Z`
}
const xLabels = computed(() => {
  const every = Math.ceil(n.value / (props.form === 'bars' ? 12 : 4))
  return props.xs.map((text, i) => ({ text, i })).filter(({ i }) => i % every === 0 && (i === 0 || n.value - 1 - i >= every / 2 || i === n.value - 1))
})

const at = ref<number | null>(null)
function point(e: PointerEvent): void {
  const box = (e.currentTarget as SVGElement).getBoundingClientRect()
  const px = ((e.clientX - box.left) / box.width) * W
  const i = props.form === 'bars' ? Math.floor((px - L) / slot.value) : Math.round(((px - L) / (W - L - R)) * (n.value - 1))
  at.value = Math.max(0, Math.min(n.value - 1, i))
}
function key(e: KeyboardEvent): void {
  const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
  if (!d) return
  e.preventDefault()
  at.value = Math.max(0, Math.min(n.value - 1, (at.value ?? -d) + d))
}
</script>

<template>
  <figure>
    <figcaption>
      <ul v-if="series.length > 1 || at !== null" class="legend">
        <li v-if="at !== null"><b>{{ xs[at] }}</b></li>
        <li v-for="s in series" :key="s.name"><i :style="{ background: s.color }" />{{ s.name }}<b v-if="at !== null" class="num">{{ rupiah(s.values[at] ?? 0) }}</b></li>
      </ul>
      <p v-else class="legend soft">{{ label }}</p>
    </figcaption>
    <svg :viewBox="`0 0 ${W} ${H}`" tabindex="0" role="img" :aria-label="label" @pointerdown="point" @pointermove="point" @pointerleave="at = null" @keydown="key" @blur="at = null">
      <g v-for="t in scale.ticks" :key="t">
        <line :x1="L" :x2="W - R" :y1="scale.y(t)" :y2="scale.y(t)" :class="{ zero: t === 0 }" class="grid" />
        <text :x="L - 6" :y="scale.y(t) + 3.5" text-anchor="end">{{ t ? brief(t) : '0' }}</text>
      </g>
      <text v-for="l in xLabels" :key="l.i" :x="x(l.i)" :y="H - 6" :text-anchor="form === 'line' && l.i === 0 ? 'start' : form === 'line' && l.i === n - 1 ? 'end' : 'middle'">{{ l.text }}</text>
      <template v-if="form === 'line'">
        <line v-if="at !== null" :x1="x(at)" :x2="x(at)" :y1="T" :y2="H - B" class="cross" />
        <path v-for="s in series" :key="s.name" :d="line(s.values)" fill="none" :stroke="s.color" stroke-width="2" stroke-linejoin="round" />
        <template v-if="at !== null"><circle v-for="s in series" :key="s.name" :cx="x(at)" :cy="scale.y(s.values[at] ?? 0)" r="4.5" :fill="s.color" stroke="var(--paper)" stroke-width="2" /></template>
      </template>
      <g v-for="(s, k) in series" v-else :key="s.name"><path v-for="(v, i) in s.values" :key="i" :d="bar(v, i, k)" :fill="s.color" :opacity="at === null || at === i ? 1 : 0.35" /></g>
    </svg>
    <!-- Dibungkus: tabel tidak mau dikecilkan jadi 1 piksel dan akan memanjangkan halaman. -->
    <div class="sr"><table>
      <caption>{{ label }}</caption>
      <tr><th /><th v-for="s in series" :key="s.name">{{ s.name }}</th></tr>
      <tr v-for="(t, i) in xs" :key="i"><th>{{ t }}</th><td v-for="s in series" :key="s.name">{{ rupiah(s.values[i] ?? 0) }}</td></tr>
    </table></div>
  </figure>
</template>

<style scoped>
figure { position: relative; }
svg { width: 100%; display: block; touch-action: pan-y; overflow: visible; }
text { font-size: 10.5px; fill: var(--ink-2); }
.grid { stroke: var(--line); }
.zero { stroke: var(--ink-2); }
.cross { stroke: var(--ink-2); stroke-dasharray: 2 3; }
.legend { display: flex; flex-wrap: wrap; gap: 2px 16px; font-size: 14px; min-height: 26px; }
.legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; }
.legend b { margin-left: 6px; font-weight: 650; }
.legend li:first-child b { margin-left: 0; }
</style>
