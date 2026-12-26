<script setup lang="ts">
import { computed, ref } from 'vue'
import { SPENDING } from '../lib/calc'
import { dateNumber, monthLength, monthName, addMonths } from '../lib/dates'
import { brief, percent, rupiah } from '../lib/money'
import { applySuggestions, base, leakMonth, leaks, ledger, mode, month, need, now, plan, report, thisMonth } from '../lib/store'
import type { Kind } from '../lib/types'
import MonthNav from '../ui/MonthNav.vue'
import { show } from '../ui/state'

const ABOUT: Partial<Record<Kind, string>> = { Tetap: 'Tetap', Kebutuhan: 'Kebutuhan', Keinginan: 'Keinginan', 'Tak Terduga': 'Tak terduga' }
const groups = computed(() => SPENDING.map((kind) => {
  const rows = report.value.rows.filter((r) => r.kind === kind)
  return { kind, rows, actual: rows.reduce((a, r) => a + r.actual, 0), plan: rows.reduce((a, r) => a + r.plan, 0) }
}).filter((g) => g.rows.length))
/** Seberapa jauh bulan sudah berjalan, untuk tanda di batang. */
const pace = computed(() => (month.value === thisMonth.value ? dateNumber(now.value) / monthLength(month.value) : month.value < thisMonth.value ? 1 : 0))
const total = computed(() => leaks.value.leaks.reduce((a, l) => a + l.yearly, 0))
const saving = computed(() => leaks.value.leaks.reduce((a, l) => a + l.saving, 0))
const all = ref(false)
const maxLeak = computed(() => Math.max(1, ...leaks.value.leaks.map((l) => l.yearly)))
const window3 = computed(() => [-2, -1, 0].map((n) => addMonths(leakMonth.value, n)))
const category = (name: string) => need.value.categories.find((c) => c.name === name)
</script>

<template>
  <div class="page">
    <section class="board">
      <MonthNav />
      <p v-if="plan.spending" class="lead">Terpakai {{ rupiah(report.spending) }} dari batas {{ rupiah(plan.spending) }}.</p>
      <p v-else class="lead">Ketuk kategori untuk mengisi batasnya. Mulai dari yang paling besar.</p>
    </section>

    <div class="split">
      <section class="paper">
        <div v-for="g in groups" :key="g.kind" class="group">
          <div class="head"><h2>{{ ABOUT[g.kind] }}</h2><span class="soft num">{{ rupiah(g.actual) }} dari {{ brief(g.plan) }}</span></div>
          <ul>
            <li v-for="r in g.rows" :key="r.name">
              <button type="button" class="row meter" @click="show({ name: 'category', category: category(r.name) })">
                <span class="name">{{ r.name }}</span>
                <span class="num"><b>{{ rupiah(r.actual) }}</b></span>
                <span class="bar" :class="{ red: r.status === 'Jebol' }"><i :style="{ transform: `scaleX(${r.plan ? Math.min(1, r.actual / r.plan) : r.actual > 0 ? 1 : 0})` }" /><u v-if="pace > 0 && pace < 1 && r.plan && g.kind !== 'Tetap' && g.kind !== 'Tak Terduga'" :style="{ left: `${pace * 100}%` }" /></span>
                <span class="num" :class="r.status === 'Jebol' ? 'over small' : 'soft'">{{ !r.plan ? 'Belum ada batas' : r.actual > r.plan ? `Lewat ${rupiah(r.actual - r.plan)}` : r.actual === r.plan ? 'Pas' : `Sisa ${rupiah(r.plan - r.actual)}` }}</span>
              </button>
            </li>
          </ul>
        </div>
        <p v-if="pace > 0 && pace < 1" class="soft small note"><u class="key" /> Garis tegak menunjukkan hari ini. Batang yang melewatinya berarti belanja lebih cepat dari bulannya.</p>
        <div class="actions">
          <button type="button" class="link" @click="show({ name: 'category' })">Tambah kategori</button>
          <button v-if="base.length" type="button" class="link" @click="applySuggestions">Hitung ulang batas dari {{ base.length }} bulan terakhir</button>
        </div>
      </section>

      <div class="side">
        <section class="paper">
          <h2>Pembagian uang per bulan</h2>
          <dl class="ledger">
            <div><dt>{{ mode === 'tetap' ? 'Pemasukan' : 'Pemasukan bulan sepi' }}</dt><dd>{{ rupiah(plan.income) }}</dd></div>
            <div><dt>Batas belanja</dt><dd>{{ rupiah(-plan.spending) }}</dd></div>
            <div><dt>Bayar utang</dt><dd>{{ rupiah(-plan.debt) }}</dd></div>
            <div><dt>Tabungan</dt><dd>{{ rupiah(-plan.savings) }}</dd></div>
            <div class="total"><dt>{{ plan.rest < 0 ? 'Kurang' : 'Uang bebas' }}</dt><dd :class="{ over: plan.rest < 0 }">{{ rupiah(plan.rest) }}</dd></div>
          </dl>
          <p v-if="plan.rest < 0" class="small">{{ mode === 'tetap' ? 'Pembagian ini melebihi pemasukan. Turunkan batas Keinginan dulu.' : `Di bulan sepi, belanja ini kurang ${rupiah(-plan.rest)}. Turunkan batas Keinginan, atau sisihkan sebesar itu waktu ramai.` }}</p>
          <button v-if="mode !== 'tetap'" type="button" class="link" @click="show({ name: 'lean' })">Ubah patokan bulan sepi</button>
          <button v-else type="button" class="link" @click="show({ name: 'category', category: need.categories.find((c) => c.kind === 'Pemasukan') })">Ubah pemasukan</button>
        </section>

        <section class="paper">
          <template v-if="leaks.leaks.length">
            <h2>Bocor {{ rupiah(total) }} setahun</h2>
            <p class="soft small">Dari catatan {{ monthName(window3[0]!) }} sampai {{ monthName(window3[2]!) }}. Kalau dibereskan, hemat sekitar {{ rupiah(saving) }}.</p>
            <ul class="rows leaks">
              <li v-for="l in all ? leaks.leaks : leaks.leaks.slice(0, 5)" :key="l.merchant">
                <div class="row meter">
                  <span class="name">{{ l.merchant }}</span><b class="num">{{ rupiah(l.yearly) }}</b>
                  <span class="bar"><i :style="{ transform: `scaleX(${l.yearly / maxLeak})` }" /></span><span class="soft num">setahun</span>
                  <span class="soft why">
                    <template v-if="l.type === 'Biaya'">Biaya bank. Cari rekening atau metode yang gratis.</template>
                    <template v-else-if="l.guessed">Jumlahnya mirip tiap bulan, seperti langganan. Hentikan kalau tidak perlu.</template>
                    <template v-else-if="l.type === 'Langganan'">Langganan. Berhenti kalau jarang dipakai.</template>
                    <template v-else-if="l.type === 'Naik'">Naik {{ percent(l.rise) }}: {{ l.months.map(brief).join(', ') }}. Batasi {{ rupiah(l.cap) }} sebulan.</template>
                    <template v-else>{{ l.times }} kali dalam {{ window3.filter((m) => ledger.has(m)).length }} bulan. Batasi {{ rupiah(l.cap) }} sebulan.</template>
                  </span>
                </div>
              </li>
            </ul>
            <button v-if="!all && leaks.leaks.length > 5" type="button" class="link" @click="all = true">Tampilkan {{ leaks.leaks.length - 5 }} lainnya</button>
          </template>
          <template v-else>
            <h2>Belum ada kebocoran terlihat</h2>
            <p class="soft small">Langganan, biaya bank, jajan kecil yang sering, dan harga yang naik akan muncul di sini setelah ada catatan satu bulan penuh.</p>
          </template>
          <button v-if="leaks.nego.length" type="button" class="link" @click="show({ name: 'script' })">Lihat naskah menawar {{ leaks.nego.map((n) => n.merchant).join(' dan ') }}</button>
        </section>
      </div>
    </div>
  </div>
</template>

<style scoped>
.lead { font-size: 17px; }
.group + .group { margin-top: 22px; }
.group .head { border-bottom: 1px solid var(--ink); padding-bottom: 6px; }
.bar { overflow: visible; }
.bar u { position: absolute; top: -3px; bottom: -3px; width: 2px; background: var(--ink); box-shadow: 0 0 0 1.5px var(--paper); }
.note { margin-top: 12px; }
.key { display: inline-block; width: 2px; height: 12px; background: var(--ink); margin-right: 6px; vertical-align: -1px; }
.actions { display: grid; justify-items: start; margin-top: 8px; }
.side { display: grid; gap: 14px; }
.ledger { margin: 10px 0 6px; }
.ledger div { display: flex; justify-content: space-between; padding: 7px 0; }
.ledger dd { font-weight: 600; }
.total { border-top: 1px solid var(--ink); border-bottom: 3px double var(--ink); }
.total dt { font-weight: 700; }
.leaks .why { grid-column: 1 / -1; }
.leaks { margin-top: 8px; }
@media (min-width: 960px) { .side { gap: 20px; } }
</style>
