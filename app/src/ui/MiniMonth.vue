<script setup lang="ts">
import { computed, ref } from 'vue'
import { addMonths, dayOf, DAYS, monthLength, monthOf, monthTitle, weekday } from '../lib/dates'
import type { Day } from '../lib/types'
const model = defineModel<Day>({ required: true })
const props = defineProps<{ max: Day }>()
const m = ref(monthOf(model.value))
const days = computed(() => Array.from({ length: monthLength(m.value) }, (_, i) => dayOf(m.value, i + 1)))
const canNext = computed(() => m.value < monthOf(props.max))
</script>

<template>
  <div>
    <div class="nav">
      <button type="button" class="link" @click="m = addMonths(m, -1)">Sebelumnya</button><b>{{ monthTitle(m) }}</b>
      <button type="button" class="link" :disabled="!canNext" @click="m = addMonths(m, 1)">Berikutnya</button>
    </div>
    <div class="grid">
      <span v-for="d in DAYS" :key="d" class="soft">{{ d[0] }}</span>
      <button v-for="(d, i) in days" :key="d" type="button" :disabled="d > max" :aria-pressed="d === model" :aria-label="d" :style="i ? undefined : { gridColumnStart: weekday(d) + 1 }" :class="{ red: weekday(d) === 0 }" @click="model = d">{{ i + 1 }}</button>
    </div>
  </div>
</template>

<style scoped>
.nav { display: flex; justify-content: space-between; align-items: center; }
.grid { display: grid; grid-template-columns: repeat(7, 1fr); text-align: center; }
.grid span { font-size: 13px; }
.grid button { height: 40px; text-align: center; font-weight: 700; border-radius: 6px; }
.red { color: var(--red); }
[aria-pressed='true'] { background: var(--ink); color: var(--paper); }
:disabled { opacity: 0.35; cursor: default; }
</style>
