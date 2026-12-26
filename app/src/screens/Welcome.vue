<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { fromBackup } from '../lib/backup'
import { dateNumber, DAYS, dayOf, monthLength, monthOf, monthTitle, weekday } from '../lib/dates'
import { newBook, now, say, setAll, uid } from '../lib/store'
import type { IncomeMode } from '../lib/types'
import MoneyInput from '../ui/MoneyInput.vue'

type Step = 'awal' | 'contoh' | 'cara' | 'isi'
const step = ref<Step>('awal')
const cara = ref<IncomeMode>('tetap')
const pay = ref(0), day = ref('25'), low = ref(0), held = ref(0)
const error = ref('')
const title = ref<HTMLElement>()
function to(s: Step, mode?: IncomeMode): void {
  if (mode) cara.value = mode
  error.value = ''
  step.value = s
  scrollTo(0, 0)
  void nextTick(() => title.value?.focus())
}
const back = () => to(step.value === 'isi' ? 'cara' : 'awal')
const WAYS: [IncomeMode, string, string][] = [
  ['tetap', 'Gaji tetap', 'Tanggal dan jumlahnya kurang lebih sama tiap bulan.'],
  ['tidak-tentu', 'Tidak tentu', 'Dagang, jasa, proyek, ojek, komisi. Kadang ramai, kadang sepi.'],
  ['campuran', 'Campuran', 'Ada gaji tetap, ditambah usaha atau sampingan.'],
]
const ASK: Record<Step, string> = { awal: '', contoh: 'Mau lihat contoh yang mana?', cara: 'Uang masuk ke rumah biasanya bagaimana?', isi: 'Kira-kira berapa?' }

// Lembar contoh: bulan ini, dengan tagihan yang dilingkari dan dicoret.
const m = monthOf(now.value), today = dateNumber(now.value)
const NOTES: Record<number, string> = { 1: 'sewa', 10: 'SPP', 15: 'internet', 20: 'listrik' }
const SPENT = ['85rb', '', '42rb', '120rb', '', '36rb', '210rb', '58rb']
const RING = 'M31 5C18 1 5 9 5 23s11 21 24 19 17-17 13-27S22 1 11 9'
const cells = computed(() => Array.from({ length: monthLength(m) }, (_, i) => {
  const n = i + 1, note = NOTES[n]
  return { n, note, paid: !!note && n < today, red: weekday(dayOf(m, n)) === 0, text: note ?? (n < today ? SPENT[n % SPENT.length] : '') }
}))
const lead = weekday(dayOf(m, 1))

async function sample(kind: IncomeMode): Promise<void> {
  const lib = await import('../lib/sample')
  const d = kind === 'tetap' ? lib.sampleData(now.value) : lib.businessSample(now.value)
  await setAll(d.book, lib.onPace(d.book, d.entries, now.value))
}
/** Titik awal kasar per kategori (persen pemasukan) sampai ada catatan sendiri. */
const SHARE: Record<string, number> = {
  'Sewa Rumah': 15, 'Listrik & Air': 4, 'Internet & Pulsa': 4, 'Sekolah Anak': 4, 'Asuransi & BPJS': 4, 'Belanja Dapur': 17, Transportasi: 6, Kesehatan: 2, 'Keperluan Rumah': 2,
  'Sosial & Sedekah': 2, 'Makan di Luar': 5, 'Kopi & Jajan': 2, 'Belanja Online': 3, 'Langganan Digital': 1, Hiburan: 2, 'Biaya Bank & Admin': 0.3, 'Tak Terduga': 2,
}
async function begin(): Promise<void> {
  const d = Number(day.value), salaried = cara.value !== 'tidak-tentu', free = cara.value !== 'tetap'
  if (salaried && !pay.value) { error.value = 'Isi pemasukan per bulan. Perkiraan juga boleh, nanti bisa diubah.'; return }
  if (salaried && !(d >= 1 && d <= 31)) { error.value = 'Tanggal gajian diisi 1 sampai 31.'; return }
  if (free && !low.value) { error.value = 'Isi perkiraan bulan paling sepi. Nanti bisa diubah.'; return }
  const { businessRules, defaultCategories, defaultRules, withBusiness } = await import('../lib/sample')
  const salary = salaried ? pay.value : 0, lean = free ? low.value : 0, total = salary + lean
  const base = defaultCategories(), main = base.find((c) => c.kind === 'Pemasukan')!.name
  const cats = (free ? withBusiness(base) : base).map((c) => ({
    ...c, limit: c.kind === 'Pemasukan' ? (c.name === main ? salary : c.name === 'Hasil Usaha' ? lean : 0) : Math.ceil((total * (SHARE[c.name] ?? 0)) / 100 / 10_000) * 10_000,
  }))
  const book = newBook(cats, free ? [...businessRules(), ...defaultRules()] : defaultRules())
  if (salaried) book.incomes = [{ id: uid(), name: 'Gaji', amount: salary, day: d }]
  if (free) {
    book.settings = { ...book.settings, incomeMode: cara.value, balance: held.value ? { amount: held.value, date: now.value, at: new Date().toISOString() } : null, assumptions: { ...book.settings.assumptions, emergencyMonths: 6 } }
    book.goals = [{ id: uid(), name: 'Dana darurat', target: null, base: 0, deadline: null, place: '' }]
  }
  await setAll(book, [])
  void navigator.storage?.persist?.()
  say(free ? 'Batas awal dibuat dari bulan sepi. Sesuaikan di Anggaran.' : 'Batas awal dibuat dari pemasukan. Sesuaikan di Anggaran.')
}
async function restore(e: Event): Promise<void> {
  const f = (e.target as HTMLInputElement).files?.[0]
  if (!f) return
  try {
    const d = fromBackup(await f.text())
    await setAll(d.book, d.entries)
    say(`${d.entries.length} catatan dipulihkan.`)
  } catch (err) { error.value = (err as Error).message }
}
</script>

<template>
  <main v-if="step === 'awal'" class="board start">
    <div class="hang" aria-hidden="true">
      <div class="leaf">
        <p class="big">{{ monthTitle(m) }}</p>
        <div class="week"><span v-for="(d, i) in DAYS" :key="d" :class="{ red: i === 0 }">{{ d.slice(0, 3) }}</span></div>
        <div class="grid">
          <div v-for="(c, i) in cells" :key="c.n" :class="{ red: c.red, today: c.n === today, future: c.n > today }" :style="i === 0 ? { gridColumnStart: lead + 1 } : undefined">
            <span class="date"><svg v-if="c.note" viewBox="0 0 48 48"><path pathLength="1" :d="RING" /><path v-if="c.paid" class="strike" pathLength="1" d="M7 39C17 31 27 20 42 8" /></svg><b>{{ c.n }}</b></span>
            <small>{{ c.text }}</small>
          </div>
        </div>
      </div>
    </div>
    <div class="say">
      <h1 class="big">Tahu tiap hari berapa&nbsp;yang&nbsp;aman dibelanjakan</h1>
      <p class="soft">Untuk yang gajian maupun yang penghasilannya tidak tentu. Tanpa akun, data tetap di perangkat ini.</p>
      <div class="acts">
        <button type="button" class="btn wide" @click="to('cara')">Mulai dengan uang saya</button>
        <button type="button" class="btn plain wide" @click="to('contoh')">Lihat dulu dengan data contoh</button>
        <label class="link file">Pulihkan cadangan<input type="file" accept=".json,application/json" @change="restore" /></label>
      </div>
      <p v-if="error" class="over" role="alert">{{ error }}</p>
    </div>
  </main>

  <main v-else class="steps">
    <header class="board">
      <button type="button" class="link" @click="back">Kembali</button>
      <h1 ref="title" class="big" tabindex="-1">{{ ASK[step] }}</h1>
    </header>
    <ul v-if="step === 'cara'" class="ways">
      <li v-for="[k, name, about] in WAYS" :key="k"><button type="button" @click="to('isi', k)"><b>{{ name }}</b><span class="soft">{{ about }}</span></button></li>
    </ul>
    <ul v-else-if="step === 'contoh'" class="ways">
      <li><button type="button" @click="sample('tetap')"><b>Keluarga karyawan</b><span class="soft">Dua gaji, masuk tanggal 25 dan 28.</span></button></li>
      <li><button type="button" @click="sample('tidak-tentu')"><b>Keluarga wiraswasta</b><span class="soft">Usaha katering, uang masuk tidak tentu.</span></button></li>
    </ul>
    <form v-else class="form" @submit.prevent="begin">
      <template v-if="cara !== 'tidak-tentu'">
        <label class="field"><span>{{ cara === 'tetap' ? 'Pemasukan rumah per bulan' : 'Gaji per bulan' }}</span><MoneyInput v-model="pay" placeholder="8.000.000" /></label>
        <label class="field"><span>Gajian tanggal</span><input v-model="day" class="input short" inputmode="numeric" maxlength="2" /></label>
      </template>
      <template v-if="cara !== 'tetap'">
        <label class="field"><span>{{ cara === 'campuran' ? 'Di luar gaji, bulan paling sepi dapat berapa?' : 'Bulan paling sepi, dapat berapa?' }}</span><MoneyInput v-model="low" :placeholder="cara === 'campuran' ? '1.500.000' : '4.000.000'" /></label>
        <p class="soft small hint">Uang untuk rumah saja, sudah dikurangi modal dan belanja usaha. Batas belanja dibuat dari angka ini, supaya bulan sepi pun tetap aman.</p>
        <label class="field"><span>Uang yang ada sekarang</span><MoneyInput v-model="held" placeholder="2.500.000" /></label>
        <p class="soft small hint">Di rekening, dompet, dan e-wallet. Modal usaha jangan ikut dihitung.</p>
      </template>
      <p v-if="error" class="over" role="alert">{{ error }}</p>
      <button type="submit" class="btn wide">Buat anggaran</button>
    </form>
  </main>
</template>

<style scoped>
.start { min-height: 100dvh; display: flex; flex-direction: column; padding: 0 20px calc(18px + env(safe-area-inset-bottom)); }
/* Lembar tergantung dari tepi atas; di layar pendek yang terpotong baris atasnya. */
.hang { flex: 1 1 0; min-height: 96px; overflow: hidden; display: flex; flex-direction: column; justify-content: flex-end; }
.leaf {
  --paper: #fff; --ink: #15211b; --ink-2: #526059; --pen: #0b6e4a; --red: #b3261e;
  background: var(--paper); color: var(--ink); padding: 18px 12px 10px; border-radius: 0 0 4px 4px; flex: 1 0 auto;
  display: flex; flex-direction: column; justify-content: flex-end;
}
.leaf p { font-size: 27px; padding: 0 6px 12px; }
.week, .grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); text-align: center; }
.week { font-size: 12.5px; font-weight: 600; color: var(--ink-2); border-bottom: 1px solid var(--ink); padding-bottom: 6px; margin-bottom: 6px; }
.grid > div { display: grid; justify-items: center; align-content: start; height: 56px; }
.date { position: relative; display: grid; place-items: center; width: 36px; height: 34px; }
.date b { font-size: 23px; font-weight: 800; font-stretch: 75%; line-height: 1; }
.red { color: var(--red); }
.future .date b { opacity: 0.6; }
small { font-size: 11px; font-weight: 500; font-stretch: 90%; line-height: 1.2; color: var(--ink-2); }
.today .date { background: var(--pen); color: #fff; border-radius: 8px; }
svg { position: absolute; inset: -3px; width: 42px; height: 40px; fill: none; stroke: var(--pen); stroke-width: 2.2; stroke-linecap: round; overflow: visible; }
.today svg { stroke: #fff; inset: 0; width: 36px; height: 34px; }
path { stroke-dasharray: 1; animation: draw 520ms 200ms var(--ease) backwards; }
.strike { animation-delay: 640ms; animation-duration: 280ms; }
@keyframes draw { from { stroke-dashoffset: 1; } }
.say { display: grid; gap: 12px; padding-top: 24px; max-width: 480px; }
.say h1 { font-size: clamp(34px, 10vw, 44px); text-wrap: balance; }
.say p { text-wrap: pretty; }
.acts { display: grid; gap: 10px; margin-top: 8px; }
.file { position: relative; cursor: pointer; justify-self: center; }
.file input { position: absolute; inset: 0; opacity: 0; font-size: 0; cursor: pointer; }
.file:focus-within { outline: 3px solid var(--pen); outline-offset: 2px; border-radius: 4px; }

.steps { min-height: 100dvh; background: var(--paper); }
.steps header { padding: calc(8px + env(safe-area-inset-top)) 20px 26px; display: grid; justify-items: start; gap: 22px; }
.steps h1 { font-size: 36px; max-width: 11em; outline: 0; text-wrap: balance; }
.ways, .form { padding: 8px 20px 40px; }
.form { padding-top: 24px; }
.ways li { border-bottom: 1px solid var(--line); }
.ways button { display: grid; gap: 3px; width: 100%; padding: 18px 0; }
.ways b { font-size: 21px; font-weight: 750; font-stretch: 85%; }
.ways button:active b { color: var(--pen); }
.short { max-width: 110px; }
.hint { margin-top: -10px; }
.form .btn { margin-top: 6px; }
@media (min-width: 960px) {
  .start { display: grid; grid-template-columns: minmax(0, 480px) 520px; justify-content: center; align-items: center; gap: 88px; }
  .start .say { padding: 0; order: -1; }
  .say h1 { font-size: 60px; }
  .hang { align-self: start; }
  .leaf { padding: 40px 26px 22px; }
  .leaf p { font-size: 40px; }
  .grid > div { height: 78px; }
  .date { width: 46px; height: 42px; }
  .date b { font-size: 31px; }
  svg { width: 54px; height: 50px; inset: -4px; }
  .today svg { width: 46px; height: 42px; }
  small { font-size: 13px; }
  .file { justify-self: start; }
  .steps { background: var(--wall); }
  .steps header { padding: 22px max(24px, calc(50vw - 280px)) 84px; }
  .steps h1 { font-size: 46px; }
  .ways, .form { width: 560px; margin: -56px auto 0; background: var(--paper); padding: 8px 28px; }
  .form { padding: 28px; }
  .ways li:last-child { border: 0; }
  .ways button:hover b { color: var(--pen); text-decoration: underline; text-underline-offset: 4px; }
}
</style>
