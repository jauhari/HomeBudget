import { computed, ref, shallowRef } from 'vue'
import { ASSUMPTIONS, baseMonths, buildLedger, buildPlan, FLEXIBLE, findLeaks, kindTotal, limitTotal, matchRule, monthReport, payOff, planCash, RUNWAY, suggestLimits, upcoming } from './calc'
import { addMonths, dateNumber, monthLength, monthOf, today } from './dates'
import * as db from './db'
import type { Bill, Book, Category, Day, Entry, Income, IncomeMode, Month, Rule } from './types'

export const uid = (): string => crypto.randomUUID()

export const ready = ref(false)
export const now = ref<Day>(today())
/** Bulan yang sedang dilihat di Kalender, Anggaran, dan Laporan. */
export const month = ref<Month>(monthOf(now.value))
export const entries = shallowRef<Entry[]>([])
export const book = shallowRef<Book | null>(null)
/** Untuk layar yang hanya tampil setelah buku ada. */
export const need = computed<Book>(() => book.value!)

// ---------------------------------------------------------------- Pesan singkat
export interface Toast { id: number; text: string; action?: { label: string; run: () => void } }
export const toast = shallowRef<Toast | null>(null)
let toastTimer = 0
export function say(text: string, run?: () => void, label = 'Urungkan'): void {
  toast.value = { id: Date.now() + Math.random(), text, action: run && { label, run } }
  clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => (toast.value = null), run ? 6000 : 3200)
}

// ---------------------------------------------------------------- Simpan
const channel = 'BroadcastChannel' in globalThis ? new BroadcastChannel('homebudget') : null
async function persist(job: Promise<void>): Promise<void> {
  if (!stored) { job.catch(() => {}); return }
  try {
    await job
    channel?.postMessage('changed')
  } catch {
    say('Gagal menyimpan ke perangkat. Kosongkan sedikit penyimpanan, lalu ulangi.')
    await reload()
  }
}
/** false bila peramban melarang penyimpanan; aplikasi tetap jalan sampai ditutup. */
let stored = true
async function reload(): Promise<void> {
  const data = await db.load()
  entries.value = data.entries
  book.value = data.book
}
if (channel) channel.onmessage = () => void reload()

export async function start(): Promise<void> {
  try { await reload() } catch {
    stored = false
    say('Penyimpanan perangkat diblokir di sini. Catatan hilang saat halaman ditutup; coba jendela biasa.')
  }
  ready.value = true
  document.addEventListener('visibilitychange', () => {
    if (document.hidden || today() === now.value) return
    if (month.value === monthOf(now.value)) month.value = monthOf(today())
    now.value = today()
  })
}

export function saveBook(patch: Partial<Book>): void {
  book.value = { ...need.value, ...patch }
  void persist(db.putBook(book.value))
}
export const saveSettings = (patch: Partial<Book['settings']>): void => saveBook({ settings: { ...need.value.settings, ...patch } })

type ListKey = 'incomes' | 'bills' | 'debts' | 'goals'
export function upsert<K extends ListKey>(key: K, item: Book[K][number]): void {
  const list = need.value[key] as Book[K][number][]
  const next = list.some((x) => x.id === item.id) ? list.map((x) => (x.id === item.id ? item : x)) : [...list, item]
  saveBook({ [key]: next } as Partial<Book>)
}
export function drop<K extends ListKey>(key: K, id: string, text: string): void {
  const before = need.value[key]
  saveBook({ [key]: (before as { id: string }[]).filter((x) => x.id !== id) } as Partial<Book>)
  say(text, () => saveBook({ [key]: before } as Partial<Book>))
}

export function putEntries(list: Entry[]): void {
  const ids = new Set(list.map((e) => e.id))
  entries.value = [...entries.value.filter((e) => !ids.has(e.id)), ...list]
  void persist(db.putEntries(list))
}
export function removeEntries(ids: string[]): void {
  const gone = new Set(ids)
  entries.value = entries.value.filter((e) => !gone.has(e.id))
  void persist(db.dropEntries(ids))
}
export async function setAll(b: Book | null, list: Entry[]): Promise<void> {
  book.value = b
  entries.value = list
  month.value = monthOf(now.value)
  await persist(db.replaceAll(b, list))
}

export function newBook(categories: Category[], rules: Rule[]): Book {
  return {
    categories, rules, incomes: [], bills: [], debts: [], goals: [],
    settings: { debtExtra: 0, debtMethod: 'avalanche', balance: null, assumptions: { ...ASSUMPTIONS }, lastBackup: null, sample: false },
  }
}

// ---------------------------------------------------------------- Turunan
export const thisMonth = computed(() => monthOf(now.value))
export const ledger = computed(() => buildLedger(entries.value, need.value.categories))
export const byDay = computed(() => {
  const map = new Map<Day, Entry[]>()
  for (const e of entries.value) {
    const list = map.get(e.date)
    if (list) list.push(e)
    else map.set(e.date, [e])
  }
  for (const list of map.values()) list.sort((a, b) => b.createdAt.localeCompare(a.createdAt))
  return map
})

function linked(key: 'debtId' | 'goalId'): Map<string, number> {
  const map = new Map<string, number>()
  for (const e of entries.value) {
    const id = e[key]
    if (id) map.set(id, (map.get(id) ?? 0) + (e.type === 'expense' ? e.amount : -e.amount))
  }
  return map
}
export const debts = computed(() => {
  const paid = linked('debtId')
  return need.value.debts.map((d) => ({ ...d, balance: Math.max(0, d.base - (paid.get(d.id) ?? 0)) }))
})
export const goals = computed(() => {
  const put = linked('goalId')
  return need.value.goals.map((g) => ({ ...g, saved: g.base + (put.get(g.id) ?? 0) }))
})
/** Kalau bulan ini sudah dibayar, rencana dimulai bulan depan. */
const nextStart = (kind: 'Utang' | 'Tabungan') =>
  kindTotal(ledger.value, thisMonth.value, need.value.categories, [kind]) > 0 ? addMonths(thisMonth.value, 1) : thisMonth.value
export const plan = computed(() => buildPlan(need.value, debts.value, goals.value, nextStart('Tabungan')))
export const debtPlans = computed(() => {
  const s = nextStart('Utang'), extra = need.value.settings.debtExtra
  return {
    start: s, avalanche: payOff(debts.value, 'avalanche', extra, s), snowball: payOff(debts.value, 'snowball', extra, s), minimum: payOff(debts.value, 'minimum', 0, s),
  }
})
export const report = computed(() => monthReport(ledger.value, month.value, plan.value.categories, need.value.settings.assumptions))

/** Bulan penuh terakhir yang ada datanya; bulan berjalan kalau itu satu-satunya. */
export const leakMonth = computed(() => {
  const before = [...ledger.value.keys()].filter((m) => m < thisMonth.value).sort()
  return before[before.length - 1] ?? thisMonth.value
})
export const leaks = computed(() => findLeaks(entries.value, ledger.value, leakMonth.value, need.value.categories, need.value.rules, need.value.settings.assumptions))

/** Saldo rekening sekarang: angka yang diisi + catatan sesudahnya. */
export const balance = computed<number | null>(() => {
  const b = need.value.settings.balance
  if (!b) return null
  const ignored = new Set(need.value.categories.filter((c) => c.kind === 'Abaikan').map((c) => c.name))
  return entries.value.reduce((sum, e) => {
    const after = e.date > b.date || (e.date === b.date && e.createdAt > b.at)
    return after && !ignored.has(e.category) ? sum + (e.type === 'income' ? e.amount : -e.amount) : sum
  }, b.amount)
})

// ---------------------------------------------------------------- Cara uang masuk
export const mode = computed<IncomeMode>(() => need.value.settings.incomeMode ?? 'tetap')
/** Gaji yang tanggal dan jumlahnya bisa dipegang. */
export const salaries = computed<Income[]>(() => (mode.value === 'tidak-tentu' ? [] : need.value.incomes))
const planned = computed(() => limitTotal(need.value.categories, ['Pemasukan']))
/** Patokan: pemasukan tidak tentu di bulan sepi. Disimpan sebagai rencana pemasukan di luar gaji. */
export const lean = computed(() => (mode.value === 'tetap' ? 0 : Math.max(0, planned.value - salaries.value.reduce((s, x) => s + x.amount, 0))))
export const USAHA = 'Hasil Usaha'
export const businessCategory = (list: readonly Category[]): Category | undefined => list.find((c) => c.name === USAHA && c.kind === 'Pemasukan') ?? list.find((c) => c.kind === 'Pemasukan')

/** Batas kategori supaya rencana pemasukan = gaji + patokan. */
function withLean(b: Book, amount: number): Category[] {
  const pay = b.settings.incomeMode === 'tidak-tentu' ? 0 : b.incomes.reduce((s, x) => s + x.amount, 0)
  const salary = b.categories.find((c) => c.kind === 'Pemasukan' && c.name !== USAHA), own = businessCategory(b.categories)
  return b.categories.map((c) => (c.kind !== 'Pemasukan' ? c : { ...c, limit: (c === own ? amount : 0) + (c === salary ? pay : 0) }))
}
export const setLean = (amount: number): void => saveBook({ categories: withLean(need.value, amount) })

export function setIncomeMode(to: IncomeMode): void {
  if (to === mode.value) return
  const b = need.value, before = { categories: b.categories, settings: b.settings }
  const months = b.settings.assumptions.emergencyMonths, next = to === 'tetap' && months === 6 ? 3 : to !== 'tetap' && months === 3 ? 6 : months
  const settings = { ...b.settings, incomeMode: to, assumptions: { ...b.settings.assumptions, emergencyMonths: next } }
  let categories = b.categories
  if (to !== 'tetap') {
    if (!categories.some((c) => c.name === USAHA)) categories = [{ name: USAHA, kind: 'Pemasukan', limit: 0 }, ...categories]
    // Dari gaji tetap belum ada patokan: rencana lama dipakai sampai diisi sendiri.
    const guess = mode.value !== 'tetap' ? lean.value : to === 'tidak-tentu' ? planned.value : 0
    categories = withLean({ ...b, categories, settings }, guess)
  }
  saveBook({ categories, settings })
  say(next === months ? 'Cara uang masuk diganti.' : `Cara uang masuk diganti. Dana darurat sekarang ${next} bulan.`, () => saveBook(before))
}

export function saveIncome(x: Income): void {
  const l = lean.value
  upsert('incomes', x)
  if (mode.value !== 'tetap') { setLean(l); return }
  // Rencana pemasukan mengikuti daftar gaji selama belum lebih besar.
  const total = need.value.incomes.reduce((s, i) => s + i.amount, 0), first = need.value.categories.find((c) => c.kind === 'Pemasukan')
  if (first && first.limit < total) saveBook({ categories: need.value.categories.map((c) => (c === first ? { ...c, limit: total } : c)) })
}
export function dropIncome(x: Income): void {
  const { incomes, categories } = need.value, l = lean.value
  saveBook({ incomes: incomes.filter((i) => i.id !== x.id) })
  if (mode.value !== 'tetap') setLean(l)
  say(`${x.name} dihapus. Catatan pemasukannya tetap ada.`, () => saveBook({ incomes, categories }))
}

/** Pemasukan tidak tentu per bulan penuh, terbaru dulu; bulan pertama yang tercatat separuh tidak ikut. */
export const incomeHistory = computed(() => {
  let first: Day = '9999'
  for (const e of entries.value) if (e.date < first) first = e.date
  const pay = salaries.value.reduce((s, x) => s + x.amount, 0)
  return [...ledger.value.keys()].filter((m) => m < thisMonth.value && (m > monthOf(first) || dateNumber(first) <= 7)).sort().reverse().slice(0, 6)
    .map((m) => ({ month: m, amount: Math.max(0, kindTotal(ledger.value, m, need.value.categories, ['Pemasukan']) - pay) }))
})
export const incomeNow = computed(() => kindTotal(ledger.value, thisMonth.value, need.value.categories, ['Pemasukan']))

const flexible = computed(() => {
  const cats = need.value.categories, kinds = new Map(cats.map((c) => [c.name, c.kind]))
  const today = (byDay.value.get(now.value) ?? []).reduce((s, e) => {
    const k = kinds.get(e.category)
    return (!k && e.type === 'expense') || (k && FLEXIBLE.includes(k)) ? s + (e.type === 'expense' ? e.amount : -e.amount) : s
  }, 0)
  return { limit: limitTotal(cats, FLEXIBLE), today }
})
export const dues = computed(() => upcoming(need.value.bills, now.value, RUNWAY, (b, m) => !!billPaid(b, m)))
/** Arus uang untuk penghasilan tidak tentu; null bila gajian tetap atau uang yang ada belum diisi. */
export const cash = computed(() => {
  if (mode.value === 'tetap' || balance.value === null) return null
  const f = flexible.value
  return planCash({ today: now.value, cash: balance.value + f.today, lean: lean.value, daily: f.limit / 30, salaries: salaries.value, dues: dues.value })
})
/** Lebihan di atas patokan yang boleh dipindah tanpa mengganggu tagihan dan belanja 30 hari. */
export const extra = computed(() => {
  if (!cash.value) return 0
  const saved = kindTotal(ledger.value, thisMonth.value, need.value.categories, ['Tabungan'])
  return Math.max(0, Math.floor(Math.min(incomeNow.value - planned.value - Math.max(0, saved - plan.value.savings), cash.value.spare) / 10_000) * 10_000)
})

/** Jatah belanja hari ini: sisa batas yang lentur dibagi rata ke sisa hari, dan tidak melebihi uang yang ada. */
export const allowance = computed(() => {
  const m = thisMonth.value, cats = need.value.categories
  const { limit, today: spentToday } = flexible.value
  const spent = kindTotal(ledger.value, m, cats, FLEXIBLE) + (ledger.value.get(m)?.uncategorised ?? 0)
  const daysLeft = monthLength(m) - dateNumber(now.value) + 1
  const left = limit - spent
  const perDay = Math.min((left + spentToday) / daysLeft, cash.value ? Math.max(0, cash.value.safe) : Infinity)
  return { limit, left, daysLeft, today: Math.floor((perDay - spentToday) / 1000) * 1000 }
})

// ---------------------------------------------------------------- Tindakan
/** Kategori untuk sebuah keterangan: dari Kamus, lalu dari catatan terakhir dengan nama yang sama. */
export function classify(text: string): { merchant: string; category: string; known: boolean } {
  const t = text.trim()
  if (!t) return { merchant: '', category: '', known: false }
  const rule = matchRule(t, need.value.rules)
  if (rule && need.value.categories.some((c) => c.name === rule.category)) return { merchant: rule.merchant, category: rule.category, known: true }
  let last: Entry | undefined
  for (const e of entries.value) if (e.category && e.counterparty.toLowerCase() === t.toLowerCase() && (!last || e.date >= last.date)) last = e
  return { merchant: t, category: last?.category ?? '', known: !!last }
}

/** Ingat pilihan kategori untuk sebuah toko. */
export function learn(text: string, merchant: string, category: string): void {
  const rules = need.value.rules
  const known = rules.some((r) => r.merchant === merchant)
  // Kata yang terlalu pendek akan cocok dengan banyak keterangan lain.
  if (!known && text.trim().length < 4) return
  saveBook({ rules: known ? rules.map((r) => (r.merchant === merchant ? { ...r, category } : r)) : [{ keyword: text.trim(), merchant, category }, ...rules] })
}

export const billPayments = computed(() => {
  const map = new Map<string, Entry>()
  for (const e of entries.value) if (e.billId) map.set(`${e.billId}|${monthOf(e.date)}`, e)
  return map
})
export const billPaid = (b: Bill, m: Month): Entry | undefined => billPayments.value.get(`${b.id}|${m}`)

/** Catatan yang belum tertaut tetapi jelas pembayaran tagihan ini, supaya tidak tercatat dua kali. */
export function findBillEntry(b: Bill, m: Month, list: readonly Entry[] = entries.value): Entry | undefined {
  const name = (matchRule(b.name, need.value.rules)?.merchant ?? b.name).toLowerCase()
  return list.find((e) => !e.billId && e.type === 'expense' && monthOf(e.date) === m && e.counterparty.toLowerCase() === name && Math.abs(e.amount - b.amount) <= 0.25 * b.amount)
}

export function linkBills(list: Entry[]): Entry[] {
  const out = [...list]
  for (const b of need.value.bills) {
    for (const m of new Set(out.map((e) => monthOf(e.date)))) {
      if (billPaid(b, m)) continue
      const e = findBillEntry(b, m, out)
      if (e) out[out.indexOf(e)] = { ...e, billId: b.id, ...(b.debtId ? { debtId: b.debtId } : {}) }
    }
  }
  return out
}

export function payBill(b: Bill, m: Month, amount = b.amount): void {
  const found = findBillEntry(b, m)
  if (found) {
    putEntries([{ ...found, billId: b.id, ...(b.debtId ? { debtId: b.debtId } : {}) }])
    say(`${b.name} dicocokkan dengan catatan yang sudah ada.`, () => putEntries([found]))
    return
  }
  const due = `${m}-${String(Math.min(b.day, monthLength(m))).padStart(2, '0')}`
  const e: Entry = {
    id: uid(), type: 'expense', amount, category: b.category, counterparty: matchRule(b.name, need.value.rules)?.merchant ?? b.name, note: b.name,
    date: m === thisMonth.value ? now.value : due < now.value ? due : now.value, createdAt: new Date().toISOString(), billId: b.id, ...(b.debtId ? { debtId: b.debtId } : {}),
  }
  putEntries([e])
  say(`${b.name} lunas.`, () => removeEntries([e.id]))
}
export function unpayBill(b: Bill, e: Entry): void {
  removeEntries([e.id])
  say(`Pembayaran ${b.name} dihapus.`, () => putEntries([e]))
}

/** Hitung ulang batas dari sampai 3 bulan penuh terakhir. */
export const base = computed(() => baseMonths(ledger.value, thisMonth.value))
export const suggestions = computed(() => suggestLimits(ledger.value, base.value, need.value.categories, need.value.settings.assumptions))
export function applySuggestions(): void {
  const before = need.value.categories
  // Patokan bulan sepi sengaja rendah, jadi tidak ditimpa rata-rata.
  saveBook({ categories: before.map((c) => (!(mode.value !== 'tetap' && c.kind === 'Pemasukan') && suggestions.value.has(c.name) ? { ...c, limit: suggestions.value.get(c.name)! } : c)) })
  say(`Batas dihitung ulang dari ${base.value.length} bulan terakhir.`, () => saveBook({ categories: before }))
}

export function renameCategory(from: string, to: string): void {
  const b = need.value
  saveBook({
    categories: b.categories.map((c) => (c.name === from ? { ...c, name: to } : c)),
    rules: b.rules.map((r) => (r.category === from ? { ...r, category: to } : r)),
    bills: b.bills.map((x) => (x.category === from ? { ...x, category: to } : x)),
  })
  const moved = entries.value.filter((e) => e.category === from).map((e) => ({ ...e, category: to }))
  if (moved.length) putEntries(moved)
}
