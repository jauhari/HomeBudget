<script setup lang="ts">
import { reactive, ref } from 'vue'
import { fromBackup, toBackup, toXlsx } from '../lib/backup'
import { dayShort } from '../lib/dates'
import { entries, ledger, mode, need, now, plan, saveSettings, say, setAll, setIncomeMode } from '../lib/store'
import type { Assumptions, IncomeMode } from '../lib/types'
import Choice from '../ui/Choice.vue'
import { install, installed, installEvent } from '../ui/install'
import Sheet from '../ui/Sheet.vue'
import { show } from '../ui/state'

defineEmits<{ closed: [] }>()
const sheet = ref<InstanceType<typeof Sheet>>()
const error = ref('')
const wiping = ref(false)
const ios = /iPhone|iPad/.test(navigator.userAgent)

async function send(name: string, data: BlobPart, type: string): Promise<boolean> {
  const file = new File([data], name, { type })
  // Di ponsel, lembar bagikan memudahkan menyimpan ke Drive atau mengirim ke pasangan.
  if (matchMedia('(pointer: coarse)').matches && navigator.canShare?.({ files: [file] })) {
    try { await navigator.share({ files: [file] }); return true } catch (e) { if ((e as Error).name === 'AbortError') return false }
  }
  const a = document.createElement('a')
  a.href = URL.createObjectURL(file)
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 10_000)
  return true
}
async function backup(): Promise<void> {
  if (!(await send(`homebudget-${now.value}.json`, toBackup(need.value, entries.value), 'application/json'))) return
  saveSettings({ lastBackup: now.value })
  say('Cadangan dibuat. Simpan di tempat selain ponsel ini.')
}
async function xlsx(): Promise<void> {
  if (await send(`homebudget-${now.value}.xlsx`, toXlsx(entries.value, ledger.value, plan.value, need.value) as BlobPart, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')) say('Berkas Excel dibuat.')
}
async function restore(e: Event): Promise<void> {
  const el = e.target as HTMLInputElement, f = el.files?.[0]
  if (!f) return
  try {
    const data = fromBackup(await f.text()), before = { book: need.value, entries: entries.value }
    await setAll(data.book, data.entries)
    error.value = ''
    say(`${data.entries.length} catatan dipulihkan.`, () => void setAll(before.book, before.entries))
    sheet.value!.close()
  } catch (err) { error.value = (err as Error).message } finally { el.value = '' }
}
async function wipe(): Promise<void> {
  const before = { book: need.value, entries: entries.value }
  sheet.value!.close()
  await setAll(null, [])
  say('Semua data di perangkat ini dihapus.', () => void setAll(before.book, before.entries))
}

function pickMode(to: IncomeMode): void {
  if (to === mode.value) return
  setIncomeMode(to)
  a.emergencyMonths = need.value.settings.assumptions.emergencyMonths
  if (to !== 'tetap') show({ name: 'lean' })
}
const a = reactive({ ...need.value.settings.assumptions })
const RATES: [keyof Assumptions, string, string][] = [
  ['cutNeeds', 'Potongan saran untuk Kebutuhan', '%'], ['cutWants', 'Potongan saran untuk Keinginan', '%'], ['surprise', 'Cadangan tak terduga dari pemasukan', '%'],
  ['savingsTarget', 'Target tabungan dari pemasukan', '%'], ['freeMoney', 'Uang bebas dari sisa', '%'], ['emergencyMonths', 'Dana darurat', 'bulan'],
]
function set(k: keyof Assumptions, unit: string, e: Event): void {
  const el = e.target as HTMLInputElement, n = Number(el.value.replace(',', '.')) / (unit === '%' ? 100 : 1)
  if (Number.isFinite(n) && n >= 0 && n <= (unit === '%' ? 1 : 24)) { a[k] = n; saveSettings({ assumptions: { ...a } }) }
  el.value = String(Math.round(a[k] * (unit === '%' ? 100 : 1) * 10) / 10)
}
</script>

<template>
  <Sheet ref="sheet" title="Data dan pengaturan" tall @closed="$emit('closed')">
    <section>
      <h3>Cadangan</h3>
      <p class="soft small">Data hanya ada di perangkat ini. Kalau ponsel hilang atau data peramban dibersihkan, hanya cadangan yang bisa mengembalikannya. {{ need.settings.lastBackup ? `Terakhir dicadangkan ${dayShort(need.settings.lastBackup)}.` : 'Belum pernah dicadangkan.' }}</p>
      <div class="acts"><button type="button" class="btn" @click="backup">Buat cadangan</button><label class="btn plain file">Pulihkan<input type="file" accept=".json,application/json" aria-label="Pulihkan dari berkas cadangan" @change="restore" /></label></div>
      <p v-if="error" class="over small" role="alert">{{ error }}</p>
    </section>
    <section>
      <h3>Cara uang masuk</h3>
      <p class="soft small">{{ mode === 'tetap' ? 'Jatah harian dihitung dari batas belanja sebulan.' : 'Jatah harian dihitung dari uang yang ada, tagihan 30 hari ke depan, dan pemasukan bulan sepi.' }}</p>
      <Choice :model-value="mode" label="Cara uang masuk" class="modes" :options="[{ value: 'tetap', text: 'Gaji tetap' }, { value: 'tidak-tentu', text: 'Tidak tentu' }, { value: 'campuran', text: 'Campuran' }]" @pick="pickMode" />
    </section>
    <section>
      <h3>Masuk dan keluar data</h3>
      <div class="list">
        <button type="button" class="link" @click="show({ name: 'import' })">Tempel mutasi rekening</button>
        <button type="button" class="link" @click="xlsx">Ekspor ke Excel</button>
        <button type="button" class="link" @click="show({ name: 'rules' })">Kamus kata kunci ({{ need.rules.length }})</button>
      </div>
    </section>
    <section v-if="!installed">
      <h3>Pasang di layar utama</h3>
      <button v-if="installEvent" type="button" class="btn plain" @click="install">Pasang HomeBudget</button>
      <p v-else class="soft small">{{ ios ? 'Di Safari: ketuk Bagikan, lalu "Tambahkan ke Layar Utama".' : 'Buka menu peramban, lalu pilih "Instal aplikasi" atau "Tambahkan ke layar utama".' }}</p>
    </section>
    <section>
      <h3>Asumsi hitungan</h3>
      <label v-for="[k, label, unit] in RATES" :key="k" class="rate"><span>{{ label }}</span><input class="input" inputmode="decimal" :value="Math.round(a[k] * (unit === '%' ? 100 : 1) * 10) / 10" @change="set(k, unit, $event)" /><span class="soft">{{ unit }}</span></label>
    </section>
    <section>
      <h3>Hapus data</h3>
      <button v-if="!wiping" type="button" class="link danger" @click="wiping = true">{{ need.settings.sample ? 'Hapus data contoh dan mulai sendiri' : 'Hapus semua data' }}</button>
      <template v-else>
        <p class="small">{{ entries.length }} catatan beserta anggaran, tagihan, utang, dan tujuan akan dihapus dari perangkat ini.</p>
        <div class="acts"><button type="button" class="btn danger" @click="wipe">Hapus semua</button><button type="button" class="btn plain" @click="wiping = false">Tidak jadi</button></div>
      </template>
    </section>
  </Sheet>
</template>

<style scoped>
section { padding: 16px 0; border-top: 1px solid var(--line); }
section:first-child { border-top: 0; padding-top: 4px; }
h3 { margin-bottom: 4px; }
.acts { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 12px; }
.modes { margin-top: 12px; }
.list { display: grid; justify-items: start; }
.file { position: relative; overflow: hidden; }
.file:focus-within { outline: 3px solid var(--pen); outline-offset: 2px; }
.file input { position: absolute; inset: 0; opacity: 0; font-size: 0; cursor: pointer; }
.danger.link { color: var(--red); }
.rate { display: grid; grid-template-columns: 1fr 72px 42px; gap: 10px; align-items: center; padding: 5px 0; font-size: 15px; }
.rate .input { text-align: right; min-height: 42px; padding: 6px 10px; }
</style>
