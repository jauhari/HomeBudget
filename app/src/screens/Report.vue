<script setup lang="ts">
import { computed } from 'vue'
import { monthReport, SPENDING } from '../lib/calc'
import { addMonths, monthName, monthShort, monthTitle } from '../lib/dates'
import { rupiah } from '../lib/money'
import { ledger, month, need, plan, report, saveBook, say, thisMonth } from '../lib/store'
import Chart from '../ui/Chart.vue'
import MonthNav from '../ui/MonthNav.vue'
import { show } from '../ui/state'

const running = computed(() => month.value === thisMonth.value)
const parts = computed(() => {
  const p = report.value.parts
  const spend = report.value.rows.filter((r) => SPENDING.includes(r.kind))
  const ok = spend.filter((r) => r.status !== 'Jebol').length
  return [
    { name: 'Sesuai batas', got: p.limits, of: 40, say: `${ok} dari ${spend.length} kategori` },
    { name: 'Tabungan', got: p.savings, of: 30, say: plan.value.savings ? `${rupiah(report.value.savings)} dari ${rupiah(plan.value.savings)}` : 'Belum ada rencana tabungan' },
    { name: 'Bayar utang', got: p.debt, of: 20, say: plan.value.debt ? `${rupiah(report.value.debt)} dari ${rupiah(plan.value.debt)}` : 'Tidak ada utang' },
    { name: 'Kas tidak minus', got: p.cash, of: 10, say: p.cash ? 'Ya' : 'Belum' },
  ]
})
const kinds = computed(() => SPENDING.map((k) => ({ k, rows: report.value.rows.filter((r) => r.kind === k && r.actual !== 0) })).filter((g) => g.rows.length))
const months = computed(() => {
  const have = [...ledger.value.keys()].filter((m) => m <= month.value).sort()
  const first = have[0] ?? month.value
  const list: string[] = []
  for (let m = addMonths(month.value, -11); m <= month.value; m = addMonths(m, 1)) if (m >= first) list.push(m)
  return list
})
const history = computed(() => months.value.map((m) => monthReport(ledger.value, m, plan.value.categories, need.value.settings.assumptions)))
const changes = computed(() => report.value.rows.filter((r) => SPENDING.includes(r.kind) && r.proposal !== r.plan))
function accept(): void {
  const before = need.value.categories, next = new Map(changes.value.map((r) => [r.name, r.proposal]))
  saveBook({ categories: before.map((c) => (next.has(c.name) ? { ...c, limit: next.get(c.name)! } : c)) })
  say('Batas baru dipakai.', () => saveBook({ categories: before }))
}
</script>

<template>
  <div class="page">
    <section class="board"><MonthNav /></section>

    <section v-if="!report.hasData" class="paper">
      <h2>Belum ada catatan di {{ monthName(month) }}</h2>
      <p class="soft">Tempel mutasi rekening untuk mengisi satu bulan sekaligus, atau catat belanja satu per satu.</p>
      <button type="button" class="btn" @click="show({ name: 'import' })">Tempel mutasi</button>
    </section>

    <div v-else class="split">
      <section class="paper">
        <h2>{{ running ? `Laporan ${monthName(month)} sejauh ini` : `Laporan ${monthName(month)}` }}</h2>
        <dl class="ledger">
          <div class="strong"><dt>Pemasukan</dt><dd>{{ rupiah(report.income) }}</dd></div>
          <template v-for="g in kinds" :key="g.k">
            <div class="kind"><dt>{{ g.k === 'Tak Terduga' ? 'Tak terduga' : g.k }}</dt><dd /></div>
            <div v-for="r in g.rows" :key="r.name" class="item"><dt>{{ r.name }}</dt><dd :class="{ over: r.status === 'Jebol' }">{{ rupiah(r.actual) }}</dd></div>
          </template>
          <div class="strong sum"><dt>Jumlah pengeluaran</dt><dd>{{ rupiah(report.spending) }}</dd></div>
          <div v-if="report.uncategorised" class="item"><dt>Belum dikategorikan</dt><dd class="over">{{ rupiah(report.uncategorised) }}</dd></div>
          <div class="item"><dt>Tabungan</dt><dd>{{ rupiah(report.savings) }}</dd></div>
          <div class="item"><dt>Bayar utang</dt><dd>{{ rupiah(report.debt) }}</dd></div>
          <div class="strong total"><dt>Sisa kas</dt><dd :class="{ over: report.cash < 0 }">{{ rupiah(report.cash) }}</dd></div>
        </dl>
        <p v-if="report.uncategorised" class="small">Skor belum akurat sampai semua belanja punya kategori. Cari yang bertulisan "Belum dikategorikan" di kalender.</p>
      </section>

      <div class="side">
        <section class="paper">
          <div class="score"><span class="big">{{ report.score }}</span><p>{{ running ? 'dari 100, masih bisa berubah sampai akhir bulan' : 'dari 100' }}</p></div>
          <ul class="rows">
            <li v-for="p in parts" :key="p.name" class="row meter">
              <span>{{ p.name }}</span><b class="num">{{ Math.round(p.got) }} dari {{ p.of }}</b>
              <span class="bar"><i :style="{ transform: `scaleX(${p.got / p.of})` }" /></span><span />
              <span class="soft">{{ p.say }}</span>
            </li>
          </ul>
        </section>

        <section v-if="history.length > 1" class="paper">
          <h2>Masuk dan keluar</h2>
          <Chart form="bars" label="Pemasukan dan pengeluaran per bulan" :xs="months.map(monthShort)" :series="[{ name: 'Pemasukan', color: 'var(--chart-1)', values: history.map((h) => h.income) }, { name: 'Pengeluaran', color: 'var(--chart-2)', values: history.map((h) => h.spending) }]" />
          <ul class="rows small">
            <li v-for="h in [...history].reverse()" :key="h.month"><button type="button" class="row past" @click="month = h.month"><span class="name">{{ monthTitle(h.month) }}</span><span class="num">Skor <b>{{ h.score }}</b></span></button></li>
          </ul>
        </section>

        <section v-if="changes.length && !running" class="paper">
          <h2>Usul batas baru</h2>
          <p class="soft small">Yang jebol disesuaikan ke kenyataan, yang jauh di bawah batas diturunkan.</p>
          <ul class="rows">
            <li v-for="r in changes" :key="r.name" class="row"><span>{{ r.name }}</span><span class="num"><s class="soft">{{ rupiah(r.plan) }}</s> <b>{{ rupiah(r.proposal) }}</b></span></li>
          </ul>
          <button type="button" class="btn plain" @click="accept">Pakai batas baru</button>
        </section>
      </div>
    </div>
  </div>
</template>

<style scoped>
.side { display: grid; gap: 14px; }
.ledger { margin-top: 12px; }
.ledger div { display: flex; justify-content: space-between; gap: 16px; padding: 5px 0; }
.ledger dd { white-space: nowrap; }
.strong { font-weight: 700; }
.kind { color: var(--ink-2); font-size: 14px; font-weight: 600; padding-top: 12px !important; }
.item dt { padding-left: 14px; }
.sum { border-top: 1px solid var(--ink); margin: 6px 0; }
.total { border-top: 1px solid var(--ink); border-bottom: 3px double var(--ink); margin-top: 8px; padding: 9px 0 !important; }
.score { display: flex; align-items: baseline; gap: 10px; }
.score .big { font-size: 72px; line-height: 0.9; }
.score p { color: var(--ink-2); max-width: 16em; }
.past { padding: 9px 0; font-size: 15px; }
h2 + p { margin: 6px 0; }
.btn { margin-top: 12px; }
@media (min-width: 960px) { .side { gap: 20px; } }
</style>
