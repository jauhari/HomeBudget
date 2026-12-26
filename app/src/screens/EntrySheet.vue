<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { addDays, dayShort, monthOf } from '../lib/dates'
import { digits as fmt, rupiah } from '../lib/money'
import { allowance, businessCategory, cash, classify, debts, entries, goals, learn, linkBills, mode, need, now, putEntries, removeEntries, say, uid } from '../lib/store'
import type { Day, Entry } from '../lib/types'
import Choice from '../ui/Choice.vue'
import MiniMonth from '../ui/MiniMonth.vue'
import Sheet from '../ui/Sheet.vue'
import { calm, flash } from '../ui/state'

const props = defineProps<{ entry?: Entry; date?: Day; preset?: Partial<Entry> }>()
defineEmits<{ closed: [] }>()
const from = { ...props.preset, ...props.entry }

const type = ref<Entry['type']>(from.type ?? 'expense')
const amount = ref(from.amount ? String(Math.round(from.amount)) : '')
const text = ref(from.counterparty ?? '')
const category = ref(from.category ?? '')
const date = ref<Day>(from.date ?? props.date ?? now.value)
const debtId = ref<string | null>(from.debtId ?? null)
const goalId = ref<string | null>(from.goalId ?? null)
const touched = ref(!!from.category)
/** Kategori dipilih sendiri di lembar ini; hanya itu yang layak diingat. */
const picked = ref(false)
const remember = ref(true)
const picking = ref(false)
const error = ref('')
const sheet = ref<InstanceType<typeof Sheet>>()
const shown = ref<HTMLElement>()

const guess = computed(() => classify(text.value))
/** Uang usaha masuk berkali-kali sebulan, jadi kategorinya langsung terisi. */
const usual = () => (type.value === 'income' && mode.value !== 'tetap' ? (businessCategory(need.value.categories)?.name ?? '') : '')
watch(guess, (g) => { if (!touched.value) category.value = g.category || usual() })
const asks = computed(() => picked.value && text.value.trim().length >= 4 && !!category.value && category.value !== guess.value.category)

const kindOf = (name: string) => need.value.categories.find((c) => c.name === name)?.kind
// Yang paling sering dipakai lebih dulu. Dihitung sekali supaya pilihan tidak berpindah saat mengetik.
const rank = new Map<string, number>()
const since = addDays(now.value, -90)
for (const e of entries.value) if (e.date >= since) rank.set(e.category, (rank.get(e.category) ?? 0) + 1)
const choices = computed(() => {
  const income = type.value === 'income'
  const list = need.value.categories.filter((c) => income || c.kind !== 'Pemasukan')
    .sort((a, b) => (income ? Number(b.kind === 'Pemasukan') - Number(a.kind === 'Pemasukan') : 0) || (rank.get(b.name) ?? 0) - (rank.get(a.name) ?? 0))
  const top = list.findIndex((c) => c.name === category.value)
  if (top > 5) list.unshift(...list.splice(top, 1))
  return list.map((c) => ({ value: c.name, text: c.name }))
})
watch(type, () => { if (kindOf(category.value) === 'Pemasukan' && type.value === 'expense') { category.value = ''; touched.value = false } else if (!category.value) category.value = usual() })

function press(k: string): void {
  error.value = ''
  if (k === 'hapus') amount.value = amount.value.slice(0, -1)
  else if ((amount.value || !/^0+$/.test(k)) && (amount.value + k).length <= 12) amount.value += k
}
function typed(e: KeyboardEvent): void {
  if ((e.target as HTMLElement).tagName === 'INPUT') { if (e.key === 'Enter') save(); return }
  if (/^\d$/.test(e.key)) press(e.key)
  else if (e.key === 'Backspace') press('hapus')
  else if (e.key === 'Enter' && (e.target as HTMLElement).tagName !== 'BUTTON') save()
}
onMounted(() => window.addEventListener('keydown', typed))
onBeforeUnmount(() => window.removeEventListener('keydown', typed))

function save(): void {
  const n = Number(amount.value)
  if (!n) {
    error.value = 'Isi jumlahnya dulu.'
    if (!calm()) shown.value?.animate([0, -7, 6, -4, 0].map((x) => ({ transform: `translateX(${x}px)` })), 240)
    return
  }
  const t = text.value.trim(), kind = kindOf(category.value)
  const merchant = guess.value.merchant || category.value
  if (asks.value && remember.value) learn(t, merchant, category.value)
  const e: Entry = {
    id: from.id ?? uid(), type: type.value, amount: n, category: category.value, counterparty: merchant, note: from.note || t, date: date.value, createdAt: from.createdAt ?? new Date().toISOString(),
    ...(kind === 'Utang' && debtId.value ? { debtId: debtId.value } : {}), ...(kind === 'Tabungan' && goalId.value ? { goalId: goalId.value } : {}),
    ...(from.billId && monthOf(from.date!) === monthOf(date.value) ? { billId: from.billId } : {}),
  }
  const old = props.entry
  putEntries(old ? [e] : linkBills([e]))
  navigator.vibrate?.(8)
  flash(e.date)
  say(old ? 'Perubahan tersimpan.' : e.type === 'income' && cash.value && !cash.value.short && allowance.value.today > 0 ? `Tersimpan. Jatah hari ini jadi ${rupiah(allowance.value.today)}.` : `Tersimpan di ${dayShort(e.date)}.`, () => (old ? putEntries([old]) : removeEntries([e.id])))
  sheet.value!.close()
}
function remove(): void {
  const e = props.entry!
  removeEntries([e.id])
  say('Catatan dihapus.', () => putEntries([e]))
  sheet.value!.close()
}
</script>

<template>
  <Sheet ref="sheet" :title="entry ? 'Ubah catatan' : 'Catat'" @closed="$emit('closed')">
    <div class="entry">
      <div class="top">
        <Choice v-model="type" label="Arah uang" :options="[{ value: 'expense', text: 'Keluar' }, { value: 'income', text: 'Masuk' }]" />
        <button type="button" class="link" :aria-expanded="picking" @click="picking = !picking">{{ date === now ? 'Hari ini' : date === addDays(now, -1) ? 'Kemarin' : dayShort(date) }}</button>
      </div>
      <MiniMonth v-if="picking" v-model="date" :max="now" @update:model-value="picking = false" />
      <p ref="shown" class="amount big" role="status" :class="{ none: !amount }"><small>Rp</small>{{ fmt(Number(amount)) }}</p>
      <p v-if="error" class="over small" role="alert">{{ error }}</p>
      <input v-model="text" class="input" aria-label="Toko atau keterangan" placeholder="Toko atau keterangan" autocomplete="off" enterkeyhint="done" maxlength="80" />
      <div class="scroll"><Choice v-model="category" label="Kategori" :options="choices" @pick="touched = picked = true" /></div>
      <Choice v-if="kindOf(category) === 'Utang' && debts.length" v-model="debtId" label="Mengurangi utang" :options="debts.map((d) => ({ value: d.id as string | null, text: d.name }))" />
      <Choice v-if="kindOf(category) === 'Tabungan' && goals.length" v-model="goalId" label="Untuk tujuan" :options="goals.map((g) => ({ value: g.id as string | null, text: g.name }))" />
      <label v-if="asks" class="check"><input v-model="remember" type="checkbox" />Selalu pakai {{ category }} untuk {{ guess.merchant }}</label>
      <div class="pad" aria-label="Angka">
        <button v-for="k in ['1', '2', '3', '4', '5', '6', '7', '8', '9', '000', '0']" :key="k" type="button" class="big" @click="press(k)">{{ k }}</button>
        <button type="button" aria-label="Hapus satu angka" @click="press('hapus')"><svg viewBox="0 0 32 24"><path d="M11 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H11l-8-8zM16 9l6 6M22 9l-6 6" /></svg></button>
      </div>
    </div>
    <template #foot>
      <button v-if="entry" type="button" class="btn danger" @click="remove">Hapus</button>
      <button type="button" class="btn wide" @click="save">Simpan</button>
    </template>
  </Sheet>
</template>

<style scoped>
.entry { display: grid; gap: 10px; }
.top { display: flex; justify-content: space-between; }
.amount { font-size: 54px; line-height: 1; padding: 4px 0; display: flex; align-items: baseline; gap: 6px; }
.amount small { font-size: 26px; }
.amount.none { color: var(--ink-2); }
.scroll { margin: 0 calc(-1 * var(--gutter)); padding: 0 var(--gutter); overflow-x: auto; scrollbar-width: none; }
.scroll :deep(.chips) { display: grid; grid-auto-flow: column; grid-template-rows: auto auto; width: max-content; justify-items: stretch; }
.scroll :deep(.chip) { text-align: center; }
.check { display: flex; gap: 10px; align-items: center; min-height: 40px; font-size: 15px; }
.check input { width: 20px; height: 20px; accent-color: var(--pen-fill); }
.pad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2px; margin: 0 -8px; user-select: none; }
.pad button { height: 50px; font-size: 27px; display: grid; place-items: center; border-radius: 8px; }
.pad button:active { background: var(--fill); }
.pad svg { width: 30px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
@media (max-height: 700px) { .pad button { height: 42px; } .amount { font-size: 42px; } }
</style>
