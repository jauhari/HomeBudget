<script setup lang="ts">
import { addMonths, monthTitle } from '../lib/dates'
import { month } from '../lib/store'
</script>

<template>
  <div class="nav">
    <h1 class="big" aria-live="polite">{{ monthTitle(month) }}</h1>
    <button type="button" aria-label="Bulan sebelumnya" @click="month = addMonths(month, -1)"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" /></svg></button>
    <button type="button" aria-label="Bulan berikutnya" @click="month = addMonths(month, 1)"><svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7" /></svg></button>
  </div>
</template>

<style scoped>
.nav { display: grid; grid-template-columns: 1fr 44px 44px; align-items: center; }
h1 { font-size: 36px; }
button { height: 44px; display: grid; place-items: center; border-radius: 8px; }
svg { width: 24px; fill: none; stroke: var(--pen); stroke-width: 2.5; stroke-linecap: round; stroke-linejoin: round; }
</style>
