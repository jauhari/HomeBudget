<script setup lang="ts">
import { ref } from 'vue'
import { fromBackup } from '../lib/backup'
import { newBook, now, say, setAll, uid } from '../lib/store'
import MoneyInput from '../ui/MoneyInput.vue'

const step = ref<'start' | 'income'>('start')
const amount = ref(0)
const day = ref('25')
const error = ref('')

async function sample(): Promise<void> {
  const { sampleData } = await import('../lib/sample')
  const d = sampleData(now.value)
  await setAll(d.book, d.entries)
}
/** Titik awal kasar per kategori (persen pemasukan) sampai ada catatan sendiri. */
const SHARE: Record<string, number> = {
  'Sewa Rumah': 15, 'Listrik & Air': 4, 'Internet & Pulsa': 4, 'Sekolah Anak': 4, 'Asuransi & BPJS': 4, 'Belanja Dapur': 17, Transportasi: 6, Kesehatan: 2, 'Keperluan Rumah': 2,
  'Sosial & Sedekah': 2, 'Makan di Luar': 5, 'Kopi & Jajan': 2, 'Belanja Online': 3, 'Langganan Digital': 1, Hiburan: 2, 'Biaya Bank & Admin': 0.3, 'Tak Terduga': 2,
}
async function begin(): Promise<void> {
  const d = Number(day.value)
  if (!amount.value) { error.value = 'Isi pemasukan per bulan. Perkiraan juga boleh, nanti bisa diubah.'; return }
  if (!(d >= 1 && d <= 31)) { error.value = 'Tanggal gajian diisi 1 sampai 31.'; return }
  const { defaultCategories, defaultRules } = await import('../lib/sample')
  const cats = defaultCategories()
  const main = cats.find((c) => c.kind === 'Pemasukan')!
  const book = newBook(cats.map((c) => ({ ...c, limit: c === main ? amount.value : Math.ceil((amount.value * (SHARE[c.name] ?? 0)) / 100 / 10_000) * 10_000 })), defaultRules())
  book.incomes = [{ id: uid(), name: 'Gaji', amount: amount.value, day: d }]
  await setAll(book, [])
  void navigator.storage?.persist?.()
  say('Batas awal dibuat dari pemasukan. Sesuaikan di Anggaran.')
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
  <main class="welcome">
    <svg class="mark" viewBox="0 0 120 120" aria-hidden="true"><path d="M18 14h84v92H18z" fill="var(--paper)" /><path d="M18 14h84v13H18z" fill="var(--red)" /><text x="60" y="86" text-anchor="middle">25</text><path class="ring" pathLength="1" d="M76 37C48 27 24 44 24 67s24 34 48 30 31-29 23-46-37-22-55-9" /></svg>
    <h1 class="big">Uang rumah, di kalender dinding</h1>
    <template v-if="step === 'start'">
      <p>Catat belanja, lingkari tagihan, dan lihat setiap hari berapa yang masih aman dipakai. Tanpa akun. Data tetap di perangkat ini.</p>
      <div class="acts">
        <button type="button" class="btn wide" @click="step = 'income'">Mulai dengan uang saya</button>
        <button type="button" class="btn wide paperish" @click="sample">Lihat dulu dengan data contoh</button>
        <label class="link file">Pulihkan cadangan<input type="file" accept=".json,application/json" @change="restore" /></label>
      </div>
    </template>
    <form v-else class="form" @submit.prevent="begin">
      <label class="field"><span>Pemasukan rumah per bulan</span><MoneyInput v-model="amount" placeholder="8.000.000" /></label>
      <label class="field"><span>Gajian tanggal</span><input v-model="day" class="input short" inputmode="numeric" maxlength="2" /></label>
      <div class="acts"><button type="submit" class="btn wide">Buat anggaran</button><button type="button" class="link" @click="step = 'start'">Kembali</button></div>
    </form>
    <p v-if="error" class="over" role="alert">{{ error }}</p>
  </main>
</template>

<style scoped>
.welcome { min-height: 100dvh; max-width: 480px; margin: 0 auto; padding: 48px 24px calc(32px + env(safe-area-inset-bottom)); display: grid; gap: 18px; align-content: center; }
.mark { width: 168px; margin-left: -10px; }
.mark text { font-size: 58px; font-weight: 800; font-stretch: 75%; fill: var(--ink); }
.ring { fill: none; stroke: var(--pen); stroke-width: 4; stroke-linecap: round; stroke-dasharray: 1; animation: draw 620ms 250ms var(--ease) backwards; }
@keyframes draw { from { stroke-dashoffset: 1; } }
h1 { font-size: 46px; text-wrap: balance; }
.acts { display: grid; gap: 10px; justify-items: center; margin-top: 8px; }
.paperish { background: var(--paper); color: var(--pen); }
.form .input { background: var(--paper); }
.short { max-width: 110px; }
.form :deep(.input) { background: var(--paper); }
.file { position: relative; cursor: pointer; }
.file input { position: absolute; inset: 0; opacity: 0; font-size: 0; cursor: pointer; }
</style>
