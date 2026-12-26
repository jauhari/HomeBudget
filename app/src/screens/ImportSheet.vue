<script setup lang="ts">
import { computed, ref } from 'vue'
import { dayShort } from '../lib/dates'
import { rupiah } from '../lib/money'
import { keywordFrom, parseStatement, type ParsedRow } from '../lib/parse'
import { entries, learn, linkBills, need, now, putEntries, removeEntries, say, uid } from '../lib/store'
import Choice from '../ui/Choice.vue'
import Sheet from '../ui/Sheet.vue'

defineEmits<{ closed: [] }>()
const sheet = ref<InstanceType<typeof Sheet>>()
const text = ref('')
const rows = ref<(ParsedRow & { use: boolean })[] | null>(null)
const skipped = ref<string[]>([])
const error = ref('')
const editing = ref<number | null>(null)

function read(): void {
  const r = parseStatement(text.value, now.value, need.value.rules, need.value.categories, entries.value)
  if (!r.rows.length) { error.value = 'Tidak ada baris dengan tanggal dan jumlah. Tiap baris perlu bentuk seperti: 03/11 INDOMARET 85.000'; return }
  error.value = ''
  skipped.value = r.skipped
  rows.value = r.rows.map((x) => ({ ...x, use: !x.duplicate }))
}
async function file(e: Event): Promise<void> {
  const f = (e.target as HTMLInputElement).files?.[0]
  if (!f) return
  if (/\.(xlsx?|pdf)$/i.test(f.name)) { error.value = 'Berkas Excel dan PDF belum bisa dibaca langsung. Buka berkasnya, salin tabelnya, lalu tempel di sini.'; return }
  text.value = await f.text()
  read()
}
const used = computed(() => rows.value?.filter((r) => r.use) ?? [])
const blank = computed(() => used.value.filter((r) => !r.category).length)
const twins = computed(() => rows.value?.filter((r) => r.duplicate).length ?? 0)
const choices = computed(() => need.value.categories.map((c) => ({ value: c.name, text: c.name })))

function pick(i: number, category: string): void {
  const r = rows.value![i]!
  learn(keywordFrom(r.note), r.counterparty, category)
  // Baris lain dari toko yang sama ikut terisi.
  for (const x of rows.value!) if (x.counterparty === r.counterparty) x.category = category
  editing.value = null
}
function save(): void {
  const at = new Date().toISOString()
  const list = linkBills(used.value.map((r) => ({ id: uid(), type: r.type, amount: r.amount, category: r.category, counterparty: r.counterparty, note: r.note, date: r.date, createdAt: at })))
  putEntries(list)
  say(`${list.length} catatan tersimpan.`, () => removeEntries(list.map((e) => e.id)))
  sheet.value!.close()
}
</script>

<template>
  <Sheet ref="sheet" title="Tempel mutasi" tall @closed="$emit('closed')">
    <div v-if="!rows" class="form">
      <p>Salin daftar transaksi dari internet banking atau Excel, lalu tempel di sini. Semuanya dibaca di perangkat ini, tidak dikirim ke mana pun.</p>
      <textarea v-model="text" class="input" rows="9" aria-label="Isi mutasi" placeholder="01/11/2026  INDOMARET  85.000&#10;02/11/2026  GOFOOD  54.000&#10;25/11/2026  GAJI  9.000.000 CR" spellcheck="false" />
      <p v-if="error" class="over" role="alert">{{ error }}</p>
      <label class="link file">Pilih berkas CSV<input type="file" accept=".csv,.txt,.tsv,text/csv,text/plain" @change="file" /></label>
    </div>
    <template v-else>
      <p>{{ rows.length }} baris terbaca{{ twins ? `, ${twins} sudah pernah dicatat dan tidak dicentang` : '' }}. {{ blank ? `${blank} belum punya kategori; ketuk untuk memilih.` : '' }}</p>
      <details v-if="skipped.length"><summary class="link">{{ skipped.length }} baris dilewati</summary><p v-for="(s, i) in skipped.slice(0, 50)" :key="i" class="small soft clip">{{ s }}</p></details>
      <ul class="rows">
        <li v-for="(r, i) in rows" :key="i" :class="{ off: !r.use }">
          <div class="line">
            <input v-model="r.use" type="checkbox" :aria-label="`Simpan ${r.note}`" />
            <button type="button" class="row" :aria-expanded="editing === i" @click="editing = editing === i ? null : i">
              <span class="name clip">{{ r.counterparty }}</span><b class="num">{{ r.type === 'income' ? '+' : '' }}{{ rupiah(r.amount) }}</b>
              <span class="soft clip"><span :class="{ over: !r.category }">{{ r.category || 'Pilih kategori' }}</span></span><span class="soft">{{ dayShort(r.date) }}</span>
            </button>
          </div>
          <div v-if="editing === i" class="edit">
            <p class="small soft">{{ r.note }}</p>
            <Choice v-model="r.type" label="Arah uang" :options="[{ value: 'expense', text: 'Uang keluar' }, { value: 'income', text: 'Uang masuk' }]" />
            <Choice :model-value="r.category" label="Kategori" :options="choices" @pick="pick(i, $event)" />
          </div>
        </li>
      </ul>
    </template>
    <template #foot>
      <button v-if="!rows" type="button" class="btn wide" @click="read">Baca mutasi</button>
      <template v-else>
        <button type="button" class="btn plain" @click="rows = null">Ulangi</button>
        <button type="button" class="btn wide" :disabled="!used.length" @click="save">Simpan {{ used.length }} catatan</button>
      </template>
    </template>
  </Sheet>
</template>

<style scoped>
textarea { resize: vertical; font-size: 15px; line-height: 1.5; }
.file { position: relative; justify-self: start; cursor: pointer; }
.file input { position: absolute; inset: 0; opacity: 0; cursor: pointer; font-size: 0; }
.rows li { content-visibility: auto; contain-intrinsic-size: auto 66px; }
.line { display: grid; grid-template-columns: 24px minmax(0, 1fr); gap: 14px; align-items: center; }
.line input { width: 22px; height: 22px; accent-color: var(--pen-fill); margin: 0; }
.off .row { opacity: 0.55; }
.edit { display: grid; gap: 12px; padding: 4px 0 16px; }
.btn:disabled { opacity: 0.5; cursor: default; }
</style>
