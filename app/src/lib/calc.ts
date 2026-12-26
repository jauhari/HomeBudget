// Mesin hitung. Semua rumus sama dengan workbook Excel (buat_anggaran.py) dan diuji
// terhadap angka di anggaran-rumah-contoh.xlsx; lihat tests/calc.test.ts.
import { addDays, addMonths, dayOf, monthLength, monthOf, monthsBetween } from './dates'
import { rupiah } from './money'
import type { Assumptions, Bill, Book, Category, Day, Debt, DebtMethod, Entry, Flag, Goal, Income, Kind, Month, Rule } from './types'

export const ASSUMPTIONS: Assumptions = {
  cutNeeds: 0.05, cutWants: 0.2, surprise: 0.02, savingsTarget: 0.1, freeMoney: 0.1, emergencyMonths: 3,
  smallAmount: 50_000, smallTimes: 4, risePct: 0.05, riseMin: 25_000, halve: 0.5, buffer: 0.1, farFromPayday: 10, tolerance: 0.05,
}

export const SPENDING: readonly Kind[] = ['Tetap', 'Kebutuhan', 'Keinginan', 'Tak Terduga']
export const FLEXIBLE: readonly Kind[] = ['Kebutuhan', 'Keinginan', 'Tak Terduga']

const EPS = 1e-9
export const roundUp = (n: number, step: number): number => Math.ceil(n / step - EPS) * step
const roundDown = (n: number, step: number): number => Math.floor(n / step + EPS) * step
const sum = <T>(list: readonly T[], f: (x: T) => number): number => list.reduce((a, x) => a + f(x), 0)

// ---------------------------------------------------------------- Buku per bulan
export interface MonthBook {
  count: number
  net: Map<string, number>
  uncategorised: number
}
export type Ledger = Map<Month, MonthBook>

/** Jumlah bersih per kategori per bulan. Pengembalian dana mengurangi kategorinya. */
export function buildLedger(entries: readonly Entry[], categories: readonly Category[]): Ledger {
  const kind = new Map(categories.map((c) => [c.name, c.kind]))
  const ledger: Ledger = new Map()
  for (const e of entries) {
    const m = monthOf(e.date)
    let book = ledger.get(m)
    if (!book) ledger.set(m, (book = { count: 0, net: new Map(), uncategorised: 0 }))
    book.count++
    const k = kind.get(e.category)
    if (!k) {
      if (e.type === 'expense') book.uncategorised += e.amount
      continue
    }
    const sign = (e.type === 'income') === (k === 'Pemasukan') ? 1 : -1
    book.net.set(e.category, (book.net.get(e.category) ?? 0) + sign * e.amount)
  }
  return ledger
}

export const net = (l: Ledger, m: Month, category: string): number => l.get(m)?.net.get(category) ?? 0
export const kindTotal = (l: Ledger, m: Month, categories: readonly Category[], kinds: readonly Kind[]): number =>
  sum(categories, (c) => (kinds.includes(c.kind) ? net(l, m, c.name) : 0))
export const limitTotal = (categories: readonly Category[], kinds: readonly Kind[]): number =>
  sum(categories, (c) => (kinds.includes(c.kind) ? c.limit : 0))

// ---------------------------------------------------------------- Kamus
/** Kata kunci terpanjang menang (GOFOOD mengalahkan GO); seri dimenangkan aturan teratas. */
export function matchRule(text: string, rules: readonly Rule[]): Rule | null {
  const t = text.toUpperCase()
  let best: Rule | null = null
  for (const r of rules) {
    if (r.keyword && t.includes(r.keyword.toUpperCase()) && (!best || r.keyword.length > best.keyword.length)) best = r
  }
  return best
}

// ---------------------------------------------------------------- Anggaran
export function baseMonths(l: Ledger, before: Month): Month[] {
  return [-3, -2, -1].map((n) => addMonths(before, n)).filter((m) => l.has(m))
}

/** Saran batas dari rata-rata bulan dasar. Utang dan Tabungan tidak di sini: datang dari daftarnya. */
export function suggestLimits(l: Ledger, months: readonly Month[], categories: readonly Category[], a: Assumptions): Map<string, number> {
  const n = Math.max(1, months.length)
  const mean = (c: Category) => sum(months, (m) => net(l, m, c.name)) / n
  const income = sum(categories, (c) => (c.kind === 'Pemasukan' ? mean(c) : 0))
  const out = new Map<string, number>()
  for (const c of categories) {
    const avg = mean(c)
    if (c.kind === 'Pemasukan') out.set(c.name, Math.round(avg))
    else if (c.kind === 'Tetap') out.set(c.name, roundUp(avg, 10_000))
    else if (c.kind === 'Kebutuhan') out.set(c.name, roundUp(avg * (1 - a.cutNeeds), 10_000))
    else if (c.kind === 'Keinginan') out.set(c.name, roundUp(avg * (1 - a.cutWants), 10_000))
    else if (c.kind === 'Tak Terduga') out.set(c.name, roundUp(Math.max(avg, income * a.surprise), 10_000))
  }
  return out
}

// ---------------------------------------------------------------- Utang
export interface DebtState extends Debt { balance: number }
export interface DebtPlan {
  interest: number
  /** Bulan sampai lunas; null = lebih dari 20 tahun. */
  months: number | null
  freeAt: Month | null
  /** Total sisa utang di akhir tiap bulan. */
  left: number[]
  order: { id: string; name: string; freeAt: Month | null }[]
  /** Yang dibayar tiap bulan per utang, searah `order`. */
  pay: number[][]
}

const DEBT_MONTHS = 240

export function debtBudget(debts: readonly DebtState[], extra: number): number {
  const active = debts.filter((d) => d.balance > 0)
  return active.length ? sum(active, (d) => d.minimum) + extra : 0
}

export function payOff(debts: readonly DebtState[], method: DebtMethod | 'minimum', extra: number, start: Month): DebtPlan {
  const list = debts.map((d, i) => ({ d, i })).filter(({ d }) => d.balance > 0)
  list.sort((x, y) => (method === 'snowball' ? x.d.balance - y.d.balance : y.d.rate - x.d.rate) || x.i - y.i)
  const total = debtBudget(debts, extra)
  const bal = list.map(({ d }) => d.balance)
  const lasted = list.map(() => 0)
  const plan: DebtPlan = { interest: 0, months: 0, freeAt: null, left: [], order: [], pay: [] }
  if (!list.length) return plan
  for (let i = 0; i < DEBT_MONTHS && bal.some((b) => b > 0); i++) {
    const owed = list.map(({ d }, k) => {
      const interest = Math.round((bal[k]! * d.rate) / 12)
      plan.interest += interest
      return bal[k]! + interest
    })
    const min = list.map(({ d }, k) => Math.min(d.minimum, owed[k]!))
    // Cicilan utang yang sudah lunas digulirkan ke utang berikutnya.
    let spare = method === 'minimum' ? 0 : Math.max(0, total - sum(min, (x) => x))
    plan.pay.push(list.map((_, k) => {
      const pay = Math.min(owed[k]!, min[k]! + spare)
      spare -= pay - min[k]!
      bal[k] = owed[k]! - pay
      if (bal[k]! > 0) lasted[k]!++
      return pay
    }))
    plan.left.push(sum(bal, (x) => x))
  }
  const done = bal.every((b) => b <= 0)
  plan.months = done ? plan.left.length : null
  plan.freeAt = done ? addMonths(start, plan.left.length - 1) : null
  plan.order = list.map(({ d }, k) => ({ id: d.id, name: d.name, freeAt: bal[k]! > 0 ? null : addMonths(start, lasted[k]!) }))
  return plan
}

// ---------------------------------------------------------------- Tabungan
export interface GoalState extends Goal { saved: number }
export type GoalStatus = 'Tercapai' | 'Isi target' | 'Tunggu giliran' | 'Mundur dari tenggat' | 'Tepat waktu'
export interface GoalPlan {
  goal: GoalState
  target: number
  order: number
  needed: number
  deposit: number
  reachedAt: Month | null
  status: GoalStatus
}

/** Dana darurat dulu, lalu tenggat terdekat. Setiap tujuan hanya mendapat sisa dari yang di depannya. */
export function planGoals(goals: readonly GoalState[], emergencyTarget: number, available: number, start: Month): GoalPlan[] {
  const rows = goals.map((goal, i) => ({ goal, i, target: goal.target ?? emergencyTarget }))
  const queue = rows.filter((r) => r.target > r.goal.saved).sort((a, b) =>
    Number(a.goal.target !== null) - Number(b.goal.target !== null) ||
    (a.goal.deadline ?? '9999').localeCompare(b.goal.deadline ?? '9999') || a.i - b.i)
  let ahead = 0
  const planned = new Map(queue.map((r, k) => {
    const rest = r.target - r.goal.saved
    const months = r.goal.deadline ? Math.max(1, monthsBetween(start, r.goal.deadline) + 1) : 12
    const needed = Math.min(rest, roundUp(rest / months, 1000))
    const deposit = Math.max(0, Math.min(needed, available - ahead))
    ahead += needed
    return [r.i, { order: k + 1, needed, deposit, rest }] as const
  }))
  return rows.map(({ goal, i, target }) => {
    const p = planned.get(i)
    if (!p) return { goal, target, order: 0, needed: 0, deposit: 0, reachedAt: null, status: target > 0 ? 'Tercapai' : 'Isi target' }
    return {
      goal, target, order: p.order, needed: p.needed, deposit: p.deposit,
      reachedAt: p.deposit > 0 ? addMonths(start, Math.ceil(p.rest / p.deposit - EPS) - 1) : null,
      status: p.deposit === 0 ? 'Tunggu giliran' : p.deposit < p.needed ? 'Mundur dari tenggat' : 'Tepat waktu',
    }
  })
}

// ---------------------------------------------------------------- Rencana bulanan
export interface Plan {
  income: number
  spending: number
  debt: number
  savings: number
  /** Belum dialokasikan. */
  rest: number
  savingsTarget: number
  /** Siap ditabung setelah uang bebas disisihkan. */
  available: number
  goals: GoalPlan[]
  /** Kategori dengan batas Utang dan Tabungan yang sudah terisi. */
  categories: Category[]
}

export function buildPlan(book: Book, debts: readonly DebtState[], goals: readonly GoalState[], start: Month): Plan {
  const a = book.settings.assumptions
  const income = limitTotal(book.categories, ['Pemasukan'])
  const spending = limitTotal(book.categories, SPENDING)
  const debt = debtBudget(debts, book.settings.debtExtra)
  const left = income - spending - debt
  const available = roundDown(Math.max(0, left) * (1 - a.freeMoney), 1000)
  const minimums = debt > 0 ? debt - book.settings.debtExtra : 0
  const emergency = roundUp(a.emergencyMonths * (limitTotal(book.categories, ['Tetap', 'Kebutuhan']) + minimums), 100_000)
  const planned = planGoals(goals, emergency, available, start)
  const savings = sum(planned, (g) => g.deposit)
  // Rencana utang/tabungan ditaruh di kategori pertama sifatnya; sisanya nol.
  const seen = new Set<Kind>()
  const categories = book.categories.map((c) => {
    if (c.kind !== 'Utang' && c.kind !== 'Tabungan') return c
    const limit = seen.has(c.kind) ? 0 : c.kind === 'Utang' ? debt : savings
    seen.add(c.kind)
    return { ...c, limit }
  })
  return { income, spending, debt, savings, rest: left - savings, savingsTarget: roundUp(income * a.savingsTarget, 10_000), available, goals: planned, categories }
}

// ---------------------------------------------------------------- Tagihan
export interface ForecastInput {
  month: Month
  fromDay: number
  balance: number
  incomes: readonly Income[]
  bills: readonly Bill[]
  transferDay: number
  transfer: number
  daily: number
}

export const mainPayday = (incomes: readonly Income[]): number =>
  incomes.length ? incomes.reduce((a, b) => (b.amount > a.amount ? b : a)).day : 1
/** Tabungan dan bayar utang ekstra keluar sehari setelah gajian. */
export const transferDay = (payday: number): number => (payday % 28) + 1

/** Saldo di akhir tiap hari, dari `fromDay` sampai akhir bulan. */
export function forecast(f: ForecastInput): number[] {
  const last = monthLength(f.month)
  const at = (d: number) => Math.max(f.fromDay, Math.min(d, last))
  let bal = f.balance
  const out: number[] = []
  for (let d = f.fromDay; d <= last; d++) {
    bal += sum(f.incomes, (x) => (Math.min(x.day, last) === d ? x.amount : 0))
    bal -= sum(f.bills, (b) => (at(b.day) === d ? b.amount : 0))
    if (f.transferDay === d) bal -= f.transfer
    bal -= f.daily
    out.push(bal)
  }
  return out
}

export const balanceNeeded = (f: ForecastInput, buffer: number): number =>
  roundUp(Math.max(0, f.balance - Math.min(...forecast(f))) + buffer * sum(f.bills, (b) => b.amount), 10_000)

/** Hari sejak gajian terdekat sebelum tagihan ini. */
export function daysAfterPayday(day: number, incomes: readonly Income[]): number {
  return Math.min(31, ...incomes.map((x) => (((day - x.day) % 31) + 31) % 31))
}

export interface BillAdvice { moveTo: number | null; enableAutopay: boolean }
export function adviseBill(b: Bill, incomes: readonly Income[], a: Assumptions): BillAdvice {
  const far = incomes.length > 0 && daysAfterPayday(b.day, incomes) > a.farFromPayday
  return { moveTo: far ? ((mainPayday(incomes) + 1) % 28) + 1 : null, enableAutopay: b.canAutopay && !b.autopay }
}

// ---------------------------------------------------------------- Kebocoran
export type LeakType = 'Biaya' | 'Langganan' | 'Kecil tapi sering' | 'Naik'
export interface Leak {
  merchant: string
  category: string
  type: LeakType
  /** Disebut langganan hanya karena jumlahnya mirip tiap bulan. */
  guessed: boolean
  months: [number, number, number]
  times: number
  rise: number
  yearly: number
  /** true = bisa dihentikan hari ini; false = dibatasi. */
  cut: boolean
  saving: number
  /** Batas baru per bulan bila dibatasi. */
  cap: number
}
export interface Negotiable { merchant: string; amount: number; offer: number }

export function findLeaks(entries: readonly Entry[], l: Ledger, last: Month, categories: readonly Category[], rules: readonly Rule[], a: Assumptions) {
  const window = [addMonths(last, -2), addMonths(last, -1), last]
  const active = Math.max(1, window.filter((m) => l.has(m)).length)
  const kinds = new Map(categories.map((c) => [c.name, c.kind]))
  const flags = new Map<string, Flag>()
  for (const r of rules) if (r.flag && !flags.has(r.merchant)) flags.set(r.merchant, r.flag)

  const shops = new Map<string, { category: string; months: [number, number, number]; times: number; seen: string }>()
  for (const e of entries) {
    const w = window.indexOf(monthOf(e.date))
    if (w < 0 || !e.counterparty) continue
    let s = shops.get(e.counterparty)
    if (!s) shops.set(e.counterparty, (s = { category: e.category, months: [0, 0, 0], times: 0, seen: '' }))
    s.months[w]! += e.type === 'expense' ? e.amount : -e.amount
    if (e.type === 'expense') s.times++
    if (e.date >= s.seen) { s.seen = e.date; s.category = e.category }
  }

  const leaks: Leak[] = []
  const nego: Negotiable[] = []
  for (const [merchant, s] of shops) {
    const kind = kinds.get(s.category)
    const flag = flags.get(merchant)
    const [m1, m2, m3] = s.months
    if (m3 <= 0 || !kind || kind === 'Pemasukan' || kind === 'Abaikan') continue
    if (flag === 'Bisa nego') nego.push({ merchant, amount: m3, offer: Math.round((m3 * 0.85) / 1000) * 1000 })

    const total = m1 + m2 + m3
    let up = 0
    if (kind !== 'Tak Terduga' && SPENDING.includes(kind) && Math.min(m1, m2) > 0) {
      // Kenaikan toko dibatasi kenaikan kategorinya: pindah dari Indomaret ke Alfamart bukan kebocoran.
      const cat = window.map((m) => net(l, m, s.category))
      up = Math.max(0, Math.min(m3 - (m1 + m2) / 2, cat[2]! - (cat[0]! + cat[1]!) / 2))
    }
    const pct = up / ((m1 + m2) / 2 || 1)
    const rise = up >= Math.max(1, a.riseMin) && pct >= a.risePct ? pct : 0
    const steady = kind === 'Keinginan' && Math.min(...s.months) > 0 && s.times === 3 && Math.max(...s.months) - Math.min(...s.months) <= 0.05 * Math.max(...s.months)
    const type: LeakType | null =
      flag === 'Biaya' ? 'Biaya'
      : flag === 'Langganan' || steady ? 'Langganan'
      : kind === 'Keinginan' && total / s.times <= a.smallAmount && s.times >= active * a.smallTimes ? 'Kecil tapi sering'
      : rise > 0 ? 'Naik' : null
    if (!type) continue
    const yearly = type === 'Naik' ? up * 12 : (total / active) * 12
    const cut = type === 'Biaya' || type === 'Langganan'
    const saving = cut ? yearly : yearly * a.halve
    const cap = Math.round((type === 'Naik' ? m3 - saving / 12 : (yearly - saving) / 12) / 1000) * 1000
    leaks.push({ merchant, category: s.category, type, guessed: type === 'Langganan' && flag !== 'Langganan', months: s.months, times: s.times, rise, yearly, cut, saving, cap })
  }
  leaks.sort((x, y) => y.yearly - x.yearly)
  nego.sort((x, y) => y.amount - x.amount)
  return { leaks: leaks.slice(0, 10), nego: nego.slice(0, 2) }
}

// ---------------------------------------------------------------- Laporan dan skor
export type RowStatus = 'Aman' | 'Sedikit lewat' | 'Jebol' | 'Tercapai' | 'Kurang'
export interface ReportRow { name: string; kind: Kind; plan: number; actual: number; status: RowStatus; proposal: number }
export interface Report {
  month: Month
  hasData: boolean
  income: number
  spending: number
  savings: number
  debt: number
  uncategorised: number
  cash: number
  rows: ReportRow[]
  score: number
  parts: { limits: number; savings: number; debt: number; cash: number }
}

/** Skor = 40 x kategori sesuai batas + 30 x tabungan + 20 x utang + 10 bila kas tidak minus. */
export function monthReport(l: Ledger, month: Month, categories: readonly Category[], a: Assumptions): Report {
  const total = (...kinds: Kind[]) => kindTotal(l, month, categories, kinds)
  const income = total('Pemasukan'), spending = total(...SPENDING), savings = total('Tabungan'), debt = total('Utang')
  const uncategorised = l.get(month)?.uncategorised ?? 0
  const ok = (c: Category) => net(l, month, c.name) <= c.limit * (1 + a.tolerance) + EPS

  const rows = categories.filter((c) => c.kind !== 'Pemasukan' && c.kind !== 'Abaikan').map((c): ReportRow => {
    const actual = net(l, month, c.name), plan = c.limit
    if (c.kind === 'Utang' || c.kind === 'Tabungan')
      return { name: c.name, kind: c.kind, plan, actual, status: actual >= plan ? 'Tercapai' : 'Kurang', proposal: plan }
    const middle = roundUp((plan + actual) / 2, 10_000)
    const proposal =
      actual > plan ? (c.kind === 'Tetap' ? roundUp(actual, 10_000) : c.kind === 'Kebutuhan' ? middle : plan)
      : c.kind !== 'Tak Terduga' && actual < 0.8 * plan ? middle : plan
    return { name: c.name, kind: c.kind, plan, actual, status: actual <= plan ? 'Aman' : ok(c) ? 'Sedikit lewat' : 'Jebol', proposal }
  })

  const spend = categories.filter((c) => SPENDING.includes(c.kind))
  const ratio = (x: number, kind: Kind) => {
    const goal = limitTotal(categories, [kind])
    return goal > 0 ? Math.max(0, Math.min(1, x / goal)) : 1
  }
  const parts = {
    limits: (40 * spend.filter(ok).length) / Math.max(1, spend.length),
    savings: 30 * ratio(savings, 'Tabungan'),
    debt: 20 * ratio(debt, 'Utang'),
    cash: income >= spending + savings + debt ? 10 : 0,
  }
  return {
    month, hasData: l.has(month), income, spending, savings, debt, uncategorised,
    cash: income - spending - savings - debt - uncategorised, rows,
    score: Math.round(parts.limits + parts.savings + parts.debt + parts.cash), parts,
  }
}

/** Naskah menelepon penyedia untuk menurunkan tagihan. */
export const negotiationScript = (n: Negotiable): { step: string; say: string }[] => [
  { step: 'Buka', say: `Halo, saya pelanggan ${n.merchant}. Saat ini saya membayar ${rupiah(n.amount)} per bulan dan sedang merapikan anggaran rumah.` },
  { step: 'Minta', say: `Apakah ada paket atau promo pelanggan lama di sekitar ${rupiah(n.offer)} per bulan dengan manfaat yang sama?` },
  { step: 'Kalau ditolak', say: 'Saya sedang membandingkan dengan penyedia lain. Bisa disambungkan ke bagian yang menangani pelanggan yang mau berhenti?' },
  { step: 'Kalau ditawari', say: 'Berlaku berapa bulan? Ada kontrak baru, denda, atau manfaat yang hilang?' },
  { step: 'Tutup', say: 'Terima kasih. Tolong kirim rinciannya lewat email atau SMS. Boleh saya catat nama Anda dan nomor laporannya?' },
]

// ---------------------------------------------------------------- Penghasilan tidak tentu
export const HORIZON = 30
export const RUNWAY = 90
export interface Due { day: Day; amount: number }

/** Tagihan yang belum dibayar: yang terlambat bulan ini jatuh hari ini, sisanya sesuai tanggal. */
export function upcoming(bills: readonly Bill[], today: Day, days: number, paid: (b: Bill, m: Month) => boolean): Due[] {
  const end = addDays(today, days - 1), out: Due[] = []
  for (let m = monthOf(today); m <= monthOf(end); m = addMonths(m, 1))
    for (const b of bills) {
      const day = dayOf(m, b.day)
      if (day <= end && !paid(b, m)) out.push({ day: day < today ? today : day, amount: b.amount })
    }
  return out
}

export interface CashInput {
  today: Day
  /** Uang yang ada sebelum belanja hari ini. */
  cash: number
  /** Pemasukan tidak tentu di bulan sepi. */
  lean: number
  /** Belanja lentur per hari menurut batas. */
  daily: number
  salaries: readonly Income[]
  dues: readonly Due[]
}
export interface CashPlan {
  /** Belanja per hari yang masih menyisakan uang untuk semua tagihan 30 hari ke depan. */
  safe: number
  /** Kekurangan terbesar untuk tagihan, walau tidak belanja sama sekali; 0 bila cukup. */
  short: number
  shortDay: Day
  /** Uang yang tetap menganggur di hari paling tipis, jadi boleh dipindah ke tabungan. */
  spare: number
  /** Hari terakhir yang masih tertutup kalau tidak ada pemasukan baru; null bila lebih dari 90 hari. */
  lastDay: Day | null
  /** Sisa uang tiap akhir hari selama 30 hari. */
  asLean: number[]
  asEmpty: number[]
}

/** Pemasukan bulan sepi dianggap datang sedikit demi sedikit mulai besok; gaji dan tagihan pada tanggalnya. */
export function planCash(c: CashInput): CashPlan {
  const plan: CashPlan = { safe: Infinity, short: 0, shortDay: c.today, spare: Infinity, lastDay: null, asLean: [], asEmpty: [] }
  let fixed = c.cash, empty = false
  for (let i = 0; i < RUNWAY; i++) {
    const day = addDays(c.today, i), n = i + 1
    // Gaji hari ini sudah ada di uang yang ada.
    if (i > 0) fixed += sum(c.salaries, (x) => (dayOf(monthOf(day), x.day) === day ? x.amount : 0))
    fixed -= sum(c.dues, (d) => (d.day === day ? d.amount : 0))
    if (!empty && fixed - c.daily * n < 0) { empty = true; plan.lastDay = addDays(c.today, i - 1) }
    if (i >= HORIZON) continue
    const have = fixed + (c.lean * i) / HORIZON
    plan.safe = Math.min(plan.safe, have / n)
    plan.spare = Math.min(plan.spare, have - c.daily * n)
    if (-have > plan.short) { plan.short = -have; plan.shortDay = day }
    plan.asLean.push(have - c.daily * n)
    plan.asEmpty.push(fixed - c.daily * n)
  }
  plan.spare = Math.max(0, plan.spare)
  return plan
}
