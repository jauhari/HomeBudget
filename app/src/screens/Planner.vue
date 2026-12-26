<script setup lang="ts">
import { computed, ref } from 'vue'
import { adviseBill, balanceNeeded, forecast, HORIZON, mainPayday, transferDay } from '../lib/calc'
import { addDays, dateNumber, dayOf, dayShort, monthLength, monthName, monthTitle, addMonths, monthShort } from '../lib/dates'
import { brief, percent, rupiah } from '../lib/money'
import { allowance, balance, billPaid, businessCategory, cash, debtPlans, debts, dues, extra, incomeHistory, incomeNow, lean, mode, need, now, payBill, plan, salaries, saveSettings, thisMonth, unpayBill } from '../lib/store'
import Chart from '../ui/Chart.vue'
import Choice from '../ui/Choice.vue'
import { show, useTween } from '../ui/state'

const part = ref<'tagihan' | 'utang' | 'tabungan'>('tagihan')
const a = computed(() => need.value.settings.assumptions)

// Tagihan
const m = computed(() => thisMonth.value)
const bills = computed(() => [...need.value.bills].sort((x, y) => x.day - y.day))
const unpaid = computed(() => bills.value.filter((b) => !billPaid(b, m.value)))
const payday = computed(() => mainPayday(salaries.value))
const outlook = computed(() => {
  if (balance.value === null || mode.value !== 'tetap') return null
  const d = dateNumber(now.value)
  const f = {
    month: m.value, fromDay: d, balance: balance.value, bills: unpaid.value, incomes: need.value.incomes.filter((x) => Math.min(x.day, monthLength(m.value)) > d),
    transferDay: transferDay(payday.value) > d ? transferDay(payday.value) : 0, transfer: plan.value.savings + (plan.value.debt ? need.value.settings.debtExtra : 0),
    daily: Math.max(0, allowance.value.left) / allowance.value.daysLeft,
  }
  const values = [balance.value, ...forecast(f)]
  const low = Math.min(...values)
  return { values, low, lowDay: dayOf(m.value, Math.max(d, d + values.indexOf(low) - 1)), need: balanceNeeded(f, a.value.buffer), xs: values.map((_, i) => (i === 0 ? 'Sekarang' : dayShort(dayOf(m.value, d + i - 1)))) }
})
const month30 = computed(() => Array.from({ length: HORIZON }, (_, i) => dayShort(addDays(now.value, i))))
const due30 = computed(() => { const end = addDays(now.value, HORIZON - 1); return dues.value.filter((d) => d.day <= end).reduce((s, d) => s + d.amount, 0) })
const usual = computed(() => incomeHistory.value.reduce((s, x) => s + x.amount, 0) / Math.max(1, incomeHistory.value.length))
/** Lebihan ditaruh di dana darurat dulu, lalu tujuan yang belum tercapai. */
const home = computed(() => plan.value.goals.filter((g) => g.target > g.goal.saved).sort((x, y) => x.order - y.order)[0])
// Tanggal uang masuk tidak pasti, jadi tidak ada tanggal yang lebih aman untuk tagihan.
const advice = computed(() => mode.value === 'tidak-tentu' ? [] : bills.value.map((b) => ({ b, s: adviseBill(b, salaries.value, a.value) })).filter((x) => x.s.moveTo || x.s.enableAutopay))

// Utang
const chosen = computed(() => debtPlans.value[need.value.settings.debtMethod])
const owed = computed(() => debts.value.reduce((s, d) => s + d.balance, 0))
const saved = computed(() => debtPlans.value.minimum.interest - chosen.value.interest)
const savedShown = useTween(() => saved.value)
const debtXs = computed(() => Array.from({ length: Math.min(120, debtPlans.value.minimum.left.length) + 1 }, (_, i) => {
  const x = addMonths(debtPlans.value.start, i - 1)
  return `${monthShort(x)} ${x.slice(2, 4)}`
}))
const debtSeries = computed(() => [
  { name: 'Rencana ini', color: 'var(--chart-1)', values: debtXs.value.map((_, i) => (i ? (chosen.value.left[i - 1] ?? 0) : owed.value)) },
  { name: 'Cicilan minimum saja', color: 'var(--chart-2)', values: debtXs.value.map((_, i) => (i ? (debtPlans.value.minimum.left[i - 1] ?? 0) : owed.value)) },
])
const gap = computed(() => debtPlans.value.snowball.interest - debtPlans.value.avalanche.interest)
const maxExtra = computed(() => Math.max(2_000_000, Math.ceil(need.value.settings.debtExtra / 500_000) * 500_000))
</script>

<template>
  <div class="page">
    <section class="board">
      <h1 class="big title">Rencana</h1>
      <Choice v-model="part" label="Bagian rencana" :options="[{ value: 'tagihan', text: 'Tagihan' }, { value: 'utang', text: 'Utang' }, { value: 'tabungan', text: 'Tabungan' }]" />
    </section>

    <div v-if="part === 'tagihan'" class="split">
      <section class="paper">
        <div class="head"><h2>Tagihan {{ monthName(m) }}</h2><span v-if="bills.length" class="soft num">{{ unpaid.length ? `${unpaid.length} belum, ${rupiah(unpaid.reduce((s, b) => s + b.amount, 0))}` : 'Semua lunas' }}</span></div>
        <ul v-if="bills.length" class="rows bills">
          <li v-for="b in bills" :key="b.id" :class="{ paid: billPaid(b, m) }">
            <span class="big day">{{ b.day }}</span>
            <button type="button" class="row" @click="show({ name: 'item', of: { kind: 'bills', item: b } })">
              <span class="name">{{ b.name }}</span><b class="num">{{ rupiah(billPaid(b, m)?.amount ?? b.amount) }}</b>
              <span v-if="!billPaid(b, m) && dayOf(m, b.day) < now" class="over small">Terlambat</span>
              <span v-else class="soft">{{ billPaid(b, m) ? `Dibayar ${dayShort(billPaid(b, m)!.date)}` : b.autopay ? 'Dibayar otomatis' : 'Bayar sendiri' }}</span>
            </button>
            <button type="button" class="tick" role="checkbox" :aria-checked="!!billPaid(b, m)" :aria-label="`${b.name} lunas`" @click="billPaid(b, m) ? unpayBill(b, billPaid(b, m)!) : payBill(b, m)">
              <svg viewBox="0 0 32 32"><rect x="4" y="4" width="24" height="24" rx="3" /><path pathLength="1" d="M8 17c3 2 4 5 5 7C16 16 21 8 29 3" /></svg>
            </button>
          </li>
        </ul>
        <p v-else class="soft">Catat tagihan rutin sekali saja. Tanggalnya dilingkari di kalender, dan Anda diingatkan 7 hari sebelumnya saat membuka aplikasi.</p>
        <button type="button" :class="bills.length ? 'link' : 'btn'" @click="show({ name: 'item', of: { kind: 'bills' } })">Tambah tagihan</button>
      </section>

      <div class="side">
        <section v-if="mode !== 'tetap'" class="paper">
          <template v-if="cash">
            <h2 v-if="cash.short" class="over">Tagihan {{ dayShort(cash.shortDay) }} kurang {{ rupiah(cash.short) }}</h2>
            <h2 v-else>{{ mode === 'campuran' ? 'Dengan gaji saja' : 'Tanpa pemasukan baru' }}, {{ !cash.lastDay ? 'cukup lebih dari 3 bulan' : cash.lastDay < now ? 'hari ini sudah kurang' : `cukup sampai ${dayShort(cash.lastDay)}` }}</h2>
            <p class="soft small">Sudah termasuk tagihan 30 hari ke depan {{ rupiah(due30) }} dan belanja harian sesuai batas.</p>
            <Chart form="line" label="Perkiraan sisa uang 30 hari" :xs="month30" :series="[{ name: 'Seperti bulan sepi', color: 'var(--chart-1)', values: cash.asLean }, { name: salaries.length ? 'Hanya gaji' : 'Tidak ada yang masuk', color: 'var(--chart-2)', values: cash.asEmpty }]" />
            <button type="button" class="link" @click="show({ name: 'balance' })">Samakan uang yang ada ({{ rupiah(balance ?? 0) }})</button>
          </template>
          <template v-else>
            <h2>Uang yang ada cukup sampai kapan?</h2>
            <p class="soft small">Isi jumlah uang yang ada sekarang. Aplikasi menghitung sampai tanggal berapa cukup kalau belum ada yang masuk lagi.</p>
            <button type="button" class="btn" @click="show({ name: 'balance' })">Isi uang yang ada</button>
          </template>
        </section>

        <section v-else class="paper">
          <template v-if="outlook">
            <h2 v-if="outlook.low >= 0">Rekening cukup sampai akhir {{ monthName(m) }}</h2>
            <h2 v-else class="over">Rekening kurang {{ rupiah(-outlook.low) }} pada {{ dayShort(outlook.lowDay) }}</h2>
            <p class="soft small">Titik terendah {{ rupiah(outlook.low) }} pada {{ dayShort(outlook.lowDay) }}, sudah termasuk tagihan, gajian, tabungan, dan jatah harian.</p>
            <Chart v-if="outlook.values.length > 2" form="line" label="Perkiraan saldo rekening" :xs="outlook.xs" :series="[{ name: 'Saldo', color: 'var(--chart-1)', values: outlook.values }]" />
            <button type="button" class="link" @click="show({ name: 'balance' })">Samakan saldo ({{ rupiah(balance ?? 0) }})</button>
          </template>
          <template v-else>
            <h2>Cukupkah saldo sampai gajian?</h2>
            <p class="soft small">Isi saldo rekening sekarang. Aplikasi menghitung hari mana yang paling tipis.</p>
            <button type="button" class="btn" @click="show({ name: 'balance' })">Isi saldo</button>
          </template>
        </section>

        <section v-if="mode !== 'tetap'" class="paper">
          <h2>Uang masuk {{ monthName(m) }} {{ rupiah(incomeNow) }}</h2>
          <p v-if="extra > 0" class="surplus">Bulan ini lebih {{ rupiah(incomeNow - plan.income) }} dari patokan, dan {{ rupiah(extra) }} aman disimpan untuk bulan sepi.
            <button v-if="home" type="button" class="btn plain" @click="show({ name: 'entry', preset: { type: 'expense', amount: Math.min(extra, home.target - home.goal.saved), category: need.categories.find((c) => c.kind === 'Tabungan')?.name, counterparty: home.goal.name, goalId: home.goal.id } })">Simpan ke {{ home.goal.name }}</button>
            <button v-else type="button" class="btn plain" @click="show({ name: 'item', of: { kind: 'goals' } })">Buat dana darurat</button>
          </p>
          <ul class="rows">
            <li><button type="button" class="row" @click="show({ name: 'lean' })"><span class="name">Patokan bulan sepi</span><b class="num">{{ rupiah(lean) }}</b><span class="soft">Dasar batas belanja sebulan</span></button></li>
            <li v-if="due30 > 0" class="row"><span>Sisihkan untuk tagihan</span><b class="num">{{ rupiah(Math.ceil(due30 / HORIZON / 1000) * 1000) }}</b><span class="soft">Dari hasil setiap hari</span></li>
            <li v-for="x in salaries" :key="x.id"><button type="button" class="row" @click="show({ name: 'item', of: { kind: 'incomes', item: x } })"><span class="name">{{ x.name }}</span><b class="num">{{ rupiah(x.amount) }}</b><span class="soft">Setiap tanggal {{ x.day }}</span></button></li>
            <li v-for="x in incomeHistory" :key="x.month" class="row"><span>{{ monthTitle(x.month) }}</span><span class="num">{{ rupiah(x.amount) }}</span></li>
            <li v-if="incomeHistory.length > 1" class="row"><span>Rata-rata</span><span class="num">{{ rupiah(usual) }}</span></li>
          </ul>
          <button type="button" class="link" @click="show({ name: 'entry', preset: { type: 'income', category: businessCategory(need.categories)?.name } })">Catat uang masuk</button>
          <button v-if="mode === 'campuran'" type="button" class="link next" @click="show({ name: 'item', of: { kind: 'incomes' } })">Tambah gaji</button>
        </section>

        <section v-else class="paper">
          <h2>Gajian</h2>
          <ul class="rows">
            <li v-for="x in need.incomes" :key="x.id"><button type="button" class="row" @click="show({ name: 'item', of: { kind: 'incomes', item: x } })"><span class="name">{{ x.name }}</span><b class="num">{{ rupiah(x.amount) }}</b><span class="soft">Setiap tanggal {{ x.day }}</span></button></li>
          </ul>
          <button type="button" class="link" @click="show({ name: 'item', of: { kind: 'incomes' } })">Tambah sumber gaji</button>
          <button type="button" class="link next" @click="show({ name: 'settings' })">Penghasilan saya tidak tentu</button>
        </section>

        <section v-if="advice.length" class="paper">
          <h2>Yang bisa dirapikan</h2>
          <p class="soft small">Tagihan yang jauh dari tanggal gajian lebih mudah meleset.</p>
          <ul class="rows">
            <li v-for="x in advice" :key="x.b.id" class="advice"><b>{{ x.b.name }}</b> <span class="soft">{{ [x.s.moveTo ? `Minta geser ke tanggal ${x.s.moveTo}.` : '', x.s.enableAutopay ? 'Aktifkan autopay.' : ''].filter(Boolean).join(' ') }}</span></li>
          </ul>
        </section>
      </div>
    </div>

    <div v-else-if="part === 'utang'" class="split">
      <section v-if="owed > 0" class="paper">
        <h2>{{ chosen.freeAt ? `Bebas utang ${monthTitle(chosen.freeAt)}` : 'Belum lunas dalam 20 tahun' }}</h2>
        <p class="soft small">Sisa {{ rupiah(owed) }}. Dibanding cicilan minimum, hemat bunga {{ rupiah(savedShown) }}.</p>
        <Chart form="line" label="Sisa utang" :xs="debtXs" :series="debtSeries" class="chart" />
        <label class="slider">
          <span class="head"><b>Bayar tambahan per bulan</b><b class="num">{{ rupiah(need.settings.debtExtra) }}</b></span>
          <input type="range" min="0" :max="maxExtra" step="50000" :value="need.settings.debtExtra" :style="{ '--p': need.settings.debtExtra / maxExtra }" @input="saveSettings({ debtExtra: +($event.target as HTMLInputElement).value })" />
        </label>
        <p class="label">Urutan pelunasan</p>
        <Choice :model-value="need.settings.debtMethod" label="Urutan pelunasan" :options="[{ value: 'avalanche', text: 'Bunga tertinggi dulu' }, { value: 'snowball', text: 'Saldo terkecil dulu' }]" @pick="saveSettings({ debtMethod: $event })" />
        <p class="soft small">{{ gap === 0 ? 'Untuk utang ini, keduanya sama hematnya.' : gap < 100_000 ? `Bedanya hanya ${rupiah(gap)}. Pilih yang lebih mudah dijalani.` : `Bunga tertinggi dulu lebih hemat ${rupiah(gap)}.` }}</p>
      </section>
      <section v-else class="paper">
        <h2>{{ debts.length ? 'Semua utang lunas' : 'Tidak ada utang tercatat' }}</h2>
        <p class="soft">{{ debts.length ? 'Uang yang tadinya untuk cicilan bisa dialihkan ke tabungan.' : 'Kalau ada kartu kredit, paylater, atau cicilan, catat di sini untuk melihat kapan lunas dan cara paling hemat membayarnya.' }}</p>
        <button v-if="!debts.length" type="button" class="btn" @click="show({ name: 'item', of: { kind: 'debts' } })">Tambah utang</button>
      </section>

      <section v-if="debts.length" class="paper">
        <h2>Daftar utang</h2>
        <ol class="rows">
          <li v-for="o in chosen.order" :key="o.id">
            <template v-for="d in debts.filter((x) => x.id === o.id)" :key="d.id">
              <button type="button" class="row" @click="show({ name: 'item', of: { kind: 'debts', item: need.debts.find((x) => x.id === d.id) } })">
                <span class="name">{{ d.name }}</span><b class="num">{{ rupiah(d.balance) }}</b>
                <span class="soft">Bunga {{ percent(d.rate, d.rate * 100 % 1 ? 1 : 0) }} setahun, minimum {{ brief(d.minimum) }}</span><span class="soft">{{ o.freeAt ? `Lunas ${monthShort(o.freeAt)} ${o.freeAt.slice(0, 4)}` : 'Tidak lunas' }}</span>
              </button>
              <p v-if="d.minimum <= Math.round(d.balance * d.rate / 12)" class="over small warn">Cicilan minimum tidak menutup bunganya, jadi saldonya tidak akan turun.</p>
              <button type="button" class="link" @click="show({ name: 'entry', preset: { type: 'expense', amount: Math.min(d.minimum, d.balance), category: need.categories.find((c) => c.kind === 'Utang')?.name, counterparty: d.name, debtId: d.id } })">Catat pembayaran</button>
            </template>
          </li>
        </ol>
        <button type="button" class="link" @click="show({ name: 'item', of: { kind: 'debts' } })">Tambah utang</button>
      </section>
    </div>

    <div v-else class="split">
      <section class="paper">
        <template v-if="plan.goals.length">
          <h2>Sisihkan {{ rupiah(plan.savings) }} sebulan</h2>
          <p class="soft small">{{ mode === 'tidak-tentu' ? 'Sisihkan setiap ada uang masuk, sebelum dipakai belanja.' : need.incomes.length ? `Paling aman ditransfer tanggal ${transferDay(payday)}, sehari setelah gajian.` : 'Transfer sehari setelah gajian supaya tidak terpakai.' }}</p>
          <ul class="rows goals">
            <li v-for="g in plan.goals" :key="g.goal.id">
              <button type="button" class="row meter" @click="show({ name: 'item', of: { kind: 'goals', item: need.goals.find((x) => x.id === g.goal.id) } })">
                <span class="name">{{ g.goal.name }}</span><span class="num"><b>{{ rupiah(g.goal.saved) }}</b></span>
                <span class="bar"><i :style="{ transform: `scaleX(${g.target ? Math.min(1, g.goal.saved / g.target) : 0})` }" /></span><span class="soft num">dari {{ brief(g.target) }}</span>
              </button>
              <p class="small soft">
                <template v-if="g.status === 'Tercapai'">Tercapai.</template>
                <template v-else-if="g.status === 'Isi target'">Isi targetnya supaya setoran bisa dihitung.</template>
                <template v-else-if="g.status === 'Tunggu giliran'">Belum kebagian bulan ini. Butuh {{ rupiah(g.needed) }} sebulan.</template>
                <template v-else>Setor {{ rupiah(g.deposit) }} sebulan, tercapai {{ monthTitle(g.reachedAt!) }}{{ g.status === 'Mundur dari tenggat' ? `, mundur dari tenggat ${monthTitle(g.goal.deadline ?? g.reachedAt!)}` : '' }}.</template>
              </p>
              <button v-if="g.status !== 'Tercapai'" type="button" class="link" @click="show({ name: 'entry', preset: { type: 'expense', amount: g.deposit, category: need.categories.find((c) => c.kind === 'Tabungan')?.name, counterparty: g.goal.name, goalId: g.goal.id } })">Catat setoran</button>
            </li>
          </ul>
        </template>
        <template v-else>
          <h2>Menabung untuk apa?</h2>
          <p class="soft">Mulai dari dana darurat, lalu mudik, sekolah, atau apa pun yang punya tanggal. Setoran bulanannya dihitung dari sisa anggaran.</p>
        </template>
        <button type="button" :class="plan.goals.length ? 'link' : 'btn'" @click="show({ name: 'item', of: { kind: 'goals' } })">Tambah tujuan</button>
      </section>
      <section class="paper">
        <h2>Dari mana angkanya</h2>
        <p class="soft">{{ mode === 'tetap' ? 'Pemasukan' : 'Pemasukan bulan sepi' }} dikurangi batas belanja dan cicilan {{ plan.income < plan.spending + plan.debt ? 'kurang' : 'menyisakan' }} {{ rupiah(Math.abs(plan.income - plan.spending - plan.debt)) }} sebulan. {{ percent(a.freeMoney) }} dibiarkan bebas, jadi {{ rupiah(plan.available) }} siap ditabung.</p>
        <p class="soft">Dana darurat diisi lebih dulu, lalu tujuan dengan tenggat terdekat. {{ plan.savings >= plan.savingsTarget ? `Rencana ini sudah mencapai target ${percent(a.savingsTarget)} dari pemasukan.` : `Target ${percent(a.savingsTarget)} dari pemasukan adalah ${rupiah(plan.savingsTarget)}.` }}</p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.title { font-size: 34px; margin-bottom: 12px; }
.side { display: grid; gap: 14px; }
.bills li { display: grid; grid-template-columns: 34px minmax(0, 1fr) 44px; gap: 10px; align-items: center; }
.day { font-size: 26px; text-align: center; }
.paid .day, .paid .name, .paid b { color: var(--ink-2); }
.tick { width: 44px; height: 44px; display: grid; place-items: center; }
.tick svg { width: 32px; fill: none; stroke: var(--ink-2); stroke-width: 1.8; overflow: visible; }
.tick path { stroke: var(--pen); stroke-width: 3.2; stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 1; stroke-dashoffset: 1; opacity: 0; transition: stroke-dashoffset 300ms var(--ease); }
.tick[aria-checked='true'] path { stroke-dashoffset: 0; opacity: 1; }
.advice { padding: 10px 0; }
.next { margin-left: 20px; }
.surplus { display: grid; gap: 12px; justify-items: start; background: var(--fill); border-radius: 10px; padding: 14px; margin: 12px 0 4px; }
.surplus .btn { background: var(--pen-fill); color: var(--on-pen); }
.side figure, .chart { margin: 12px 0; }
.slider { display: grid; gap: 4px; margin-bottom: 16px; }
.label { margin-bottom: 8px; }
.label ~ .soft { margin-top: 10px; }
input[type='range'] { appearance: none; width: 100%; height: 44px; margin: 0; background: linear-gradient(var(--fill) 0 0) center / 100% 6px no-repeat; background-image: linear-gradient(90deg, var(--pen-fill) calc(var(--p) * 100%), var(--fill) 0); cursor: pointer; }
input[type='range']::-webkit-slider-thumb { appearance: none; width: 28px; height: 28px; border-radius: 50%; background: var(--pen-fill); border: 4px solid var(--paper); box-shadow: 0 0 0 1.5px var(--pen-fill); }
input[type='range']::-moz-range-thumb { width: 20px; height: 20px; border-radius: 50%; background: var(--pen-fill); border: 4px solid var(--paper); box-shadow: 0 0 0 1.5px var(--pen-fill); }
.warn { padding-bottom: 6px; }
.goals li { padding-bottom: 4px; }
section > .btn, p + .btn { margin-top: 14px; }
.paper > p + p { margin-top: 10px; }
h2 + p { margin-top: 6px; }
@media (min-width: 960px) { .side { gap: 20px; } .title { font-size: 46px; } }
</style>
