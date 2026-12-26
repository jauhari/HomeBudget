<script setup lang="ts">
// Satu formulir untuk gaji, tagihan, utang, dan tujuan tabungan.
import { computed, reactive, ref } from 'vue'
import { addMonths, monthTitle } from '../lib/dates'
import { debts, drop, goals, need, say, saveBook, thisMonth, uid, upsert, classify } from '../lib/store'
import type { Bill, Debt, Goal, Income } from '../lib/types'
import Choice from '../ui/Choice.vue'
import MoneyInput from '../ui/MoneyInput.vue'
import Sheet from '../ui/Sheet.vue'
import type { Item } from '../ui/state'

const props = defineProps<{ of: Item }>()
defineEmits<{ closed: [] }>()
const sheet = ref<InstanceType<typeof Sheet>>()
const { kind } = props.of
const old = props.of.item
const NAMES = { incomes: ['Sumber gaji', 'Gaji'], bills: ['Tagihan', 'Listrik PLN'], debts: ['Utang', 'Kartu kredit'], goals: ['Tujuan tabungan', 'Mudik Lebaran'] } as const
const title = `${old ? 'Ubah' : 'Tambah'} ${NAMES[kind][0].toLowerCase()}`

const b = old as Partial<Bill & Debt & Goal & Income> | undefined
const f = reactive({
  name: b?.name ?? '', amount: b?.amount ?? 0, day: String(b?.day ?? ''), category: b?.category ?? '', canAutopay: b?.canAutopay ?? true, autopay: b?.autopay ?? false, debtId: (b?.debtId ?? null) as string | null,
  balance: kind === 'debts' ? (debts.value.find((d) => d.id === b?.id)?.balance ?? 0) : kind === 'goals' ? (goals.value.find((g) => g.id === b?.id)?.saved ?? 0) : 0,
  rate: b?.rate ? String(Math.round(b.rate * 1000) / 10).replace('.', ',') : '', minimum: b?.minimum ?? 0,
  target: b?.target ?? 0, emergency: kind === 'goals' && !!old && b?.target === null, deadline: (b?.deadline ?? null) as string | null, place: b?.place ?? '',
})
const hasEmergency = computed(() => need.value.goals.some((g) => g.target === null && g.id !== b?.id))
const spendable = computed(() => need.value.categories.filter((c) => c.kind !== 'Pemasukan' && c.kind !== 'Abaikan').sort((x, y) => Number(y.name === b?.category) - Number(x.name === b?.category)).map((c) => ({ value: c.name, text: c.name })))
const isDebt = computed(() => need.value.categories.find((c) => c.name === f.category)?.kind === 'Utang')
const error = ref('')
function guess(): void { if (kind === 'bills' && !f.category) f.category = classify(f.name).category }

function save(): void {
  const name = f.name.trim() || (f.emergency ? 'Dana darurat' : ''), id = b?.id ?? uid(), day = Number(f.day)
  const fail = (t: string) => { error.value = t }
  if (!name) return fail('Isi namanya dulu.')
  if (kind === 'incomes' || kind === 'bills') {
    if (!f.amount) return fail('Isi jumlahnya dulu.')
    if (!(day >= 1 && day <= 31)) return fail('Tanggal diisi 1 sampai 31.')
  }
  if (kind === 'incomes') {
    upsert('incomes', { id, name, amount: f.amount, day })
    // Rencana pemasukan mengikuti daftar gaji selama belum lebih besar.
    const total = need.value.incomes.reduce((s, x) => s + x.amount, 0), first = need.value.categories.find((c) => c.kind === 'Pemasukan')
    if (first && first.limit < total) saveBook({ categories: need.value.categories.map((c) => (c === first ? { ...c, limit: total } : c)) })
  } else if (kind === 'bills') {
    if (!f.category) return fail('Pilih kategorinya.')
    upsert('bills', { id, name, amount: f.amount, day, category: f.category, canAutopay: f.canAutopay, autopay: f.canAutopay && f.autopay, ...(isDebt.value && f.debtId ? { debtId: f.debtId } : {}) })
  } else if (kind === 'debts') {
    const rate = Number(f.rate.replace(',', '.')) / 100
    if (!f.balance && !old) return fail('Isi sisa utangnya.')
    if (!(rate >= 0 && rate <= 5)) return fail('Bunga diisi dalam persen per tahun, misalnya 21.')
    if (!f.minimum) return fail('Isi cicilan minimum per bulan.')
    const paid = old ? (old as Debt).base - (debts.value.find((d) => d.id === id)?.balance ?? 0) : 0
    upsert('debts', { id, name, base: f.balance + paid, rate, minimum: f.minimum })
  } else {
    if (!f.emergency && !f.target) return fail('Isi target yang ingin dicapai.')
    const put = old ? (goals.value.find((g) => g.id === id)?.saved ?? 0) - (old as Goal).base : 0
    upsert('goals', { id, name, target: f.emergency ? null : f.target, base: f.balance - put, deadline: f.deadline, place: f.place.trim() })
  }
  say(old ? 'Perubahan tersimpan.' : `${name} ditambahkan.`)
  sheet.value!.close()
}
function remove(): void {
  drop(kind, b!.id!, `${b!.name} dihapus. Catatan pembayarannya tetap ada.`)
  sheet.value!.close()
}
const shift = (n: number) => { const to = addMonths(f.deadline ?? thisMonth.value, n); if (to >= thisMonth.value) f.deadline = to }
</script>

<template>
  <Sheet ref="sheet" :title="title" @closed="$emit('closed')">
    <form class="form" @submit.prevent="save">
      <Choice v-if="kind === 'goals' && !hasEmergency" v-model="f.emergency" label="Jenis tujuan" :options="[{ value: true, text: 'Dana darurat' }, { value: false, text: 'Tujuan lain' }]" />
      <label class="field"><span>Nama</span><input v-model="f.name" class="input" :placeholder="f.emergency ? 'Dana darurat' : NAMES[kind][1]" maxlength="60" autocomplete="off" @blur="guess" /></label>

      <template v-if="kind === 'incomes' || kind === 'bills'">
        <label class="field"><span>Jumlah per bulan</span><MoneyInput v-model="f.amount" /></label>
        <label class="field"><span>{{ kind === 'bills' ? 'Jatuh tempo tanggal' : 'Gajian tanggal' }}</span><input v-model="f.day" class="input short" inputmode="numeric" maxlength="2" placeholder="25" /></label>
      </template>
      <template v-if="kind === 'bills'">
        <div class="field"><span>Kategori</span><Choice v-model="f.category" label="Kategori" :options="spendable" /></div>
        <div v-if="isDebt && debts.length" class="field"><span>Mengurangi utang</span><Choice v-model="f.debtId" label="Mengurangi utang" :options="debts.map((d) => ({ value: d.id as string | null, text: d.name }))" /></div>
        <div class="field"><span>Bayar otomatis (autopay)</span><Choice :model-value="!f.canAutopay ? 'none' : f.autopay ? 'on' : 'off'" label="Autopay" :options="[{ value: 'on', text: 'Sudah aktif' }, { value: 'off', text: 'Belum aktif' }, { value: 'none', text: 'Tidak bisa' }]" @pick="f.canAutopay = $event !== 'none'; f.autopay = $event === 'on'" /></div>
      </template>
      <template v-if="kind === 'debts'">
        <label class="field"><span>Sisa utang sekarang</span><MoneyInput v-model="f.balance" /></label>
        <label class="field"><span>Bunga per tahun (%)</span><input v-model="f.rate" class="input short" inputmode="decimal" placeholder="21" maxlength="5" /></label>
        <label class="field"><span>Cicilan minimum per bulan</span><MoneyInput v-model="f.minimum" /></label>
      </template>
      <template v-if="kind === 'goals'">
        <p v-if="f.emergency" class="soft small">Targetnya {{ need.settings.assumptions.emergencyMonths }} kali biaya tetap, kebutuhan, dan cicilan minimum. Dihitung otomatis dari anggaran.</p>
        <label v-else class="field"><span>Target</span><MoneyInput v-model="f.target" /></label>
        <label class="field"><span>Sudah terkumpul</span><MoneyInput v-model="f.balance" /></label>
        <div class="field"><span>Tenggat</span>
          <div class="step"><button type="button" class="btn plain" aria-label="Mundurkan satu bulan" @click="shift(-1)">−</button><b aria-live="polite">{{ f.deadline ? monthTitle(f.deadline) : 'Tanpa tenggat' }}</b><button type="button" class="btn plain" aria-label="Majukan satu bulan" @click="shift(1)">+</button></div>
          <button v-if="f.deadline" type="button" class="link" @click="f.deadline = null">Tanpa tenggat</button>
        </div>
        <label class="field"><span>Disimpan di</span><input v-model="f.place" class="input" placeholder="Rekening atau kantong terpisah" maxlength="60" /></label>
      </template>
      <p v-if="error" class="over" role="alert">{{ error }}</p>
      <button type="submit" hidden />
    </form>
    <template #foot>
      <button v-if="old" type="button" class="btn danger" @click="remove">Hapus</button>
      <button type="button" class="btn wide" @click="save">Simpan</button>
    </template>
  </Sheet>
</template>

<style scoped>
.short { max-width: 110px; }
.step { display: grid; grid-template-columns: 52px 1fr 52px; align-items: center; text-align: center; }
.step .btn { padding: 0; font-size: 22px; }
</style>
