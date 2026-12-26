// Data contoh yang sama dengan workbook, digeser supaya bulan terakhirnya adalah bulan ini.
import data from './sample.json'
import { ASSUMPTIONS, buildLedger, FLEXIBLE, limitTotal, matchRule, suggestLimits } from './calc'
import { addDays, addMonths, dateNumber, dayOf, monthLength, monthOf, monthsBetween } from './dates'
import type { Book, Category, Day, Entry, Flag, Kind, Rule } from './types'

export const defaultCategories = (): Category[] => data.kategori.map(([name, kind]) => ({ name: name!, kind: kind as Kind, limit: 0 }))
export const defaultRules = (): Rule[] =>
  data.kamus.map(([keyword, merchant, category, flag]) => ({ keyword: keyword!, merchant: merchant!, category: category!, ...(flag ? { flag: flag as Flag } : {}) }))

export function sampleData(now: Day, newId: () => string = () => crypto.randomUUID()): { book: Book; entries: Entry[] } {
  const shift = monthsBetween('2026-11', monthOf(now))
  const rules = defaultRules()
  const debts = data.utang.map(([name, base, rate, minimum]) => ({ id: newId(), name: name as string, base: base as number, rate: rate as number, minimum: minimum as number }))
  const bills = data.tagihan.map(([name, amount, day, can, on]) => {
    const category = matchRule(name as string, rules)?.category ?? 'Langganan Digital'
    const debt = debts.find((d) => (name as string).startsWith(d.name))
    return { id: newId(), name: name as string, category, amount: amount as number, day: day as number, canAutopay: can === 'Ya', autopay: on === 'Ya', ...(debt ? { debtId: debt.id } : {}) }
  })
  const entries: Entry[] = []
  for (const [date, note, out, inn] of data.transaksi as [string, string, number | null, number | null][]) {
    const month = addMonths(monthOf(date), shift)
    const day = dayOf(month, dateNumber(date))
    if (day > now) continue
    const rule = matchRule(note, rules)
    const merchant = rule?.merchant ?? note
    const bill = bills.find((b) => (matchRule(b.name, rules)?.merchant ?? b.name) === merchant)
    entries.push({
      id: newId(), type: inn ? 'income' : 'expense', amount: (inn ?? out)!, category: rule?.category ?? '',
      counterparty: merchant, note, date: day, createdAt: `${day}T12:00:00.000Z`,
      ...(bill && !entries.some((e) => e.billId === bill.id && monthOf(e.date) === month) ? { billId: bill.id } : {}),
    })
  }
  const categories = defaultCategories()
  const first = addMonths('2026-08', shift)
  const limits = suggestLimits(buildLedger(entries, categories), [0, 1, 2].map((n) => addMonths(first, n)), categories, ASSUMPTIONS)
  return {
    entries,
    book: {
      categories: categories.map((c) => ({ ...c, limit: limits.get(c.name) ?? 0 })),
      rules, bills, debts,
      incomes: data.pemasukan.map(([name, amount, day]) => ({ id: newId(), name: name as string, amount: amount as number, day: day as number })),
      goals: data.tujuan.map(([name, target, base, deadline, place]) => ({
        id: newId(), name: name as string, target: target as number | null, base: base as number,
        deadline: addMonths(deadline as string, shift), place: place as string,
      })),
      settings: {
        debtExtra: data.ekstra, debtMethod: 'avalanche', assumptions: { ...ASSUMPTIONS }, lastBackup: null, sample: true,
        balance: { amount: data.saldo, date: addMonths(monthOf(now), -1) + '-28', at: `${addMonths(monthOf(now), -1)}-28T23:59:59.000Z` },
      },
    },
  }
}

/** Uang masuk usaha katering: jumlah dan tanggalnya berubah-ubah, bulan kedua sepi. */
const ORDERS = [14_200_000, 11_000_000, 16_400_000, 13_600_000]
const PARTS = [[2, 0.16], [6, 0.08], [9, 0.12], [13, 0.15], [16, 0.07], [20, 0.14], [24, 0.18], [28, 0.1]] as const

export const businessRules = (): Rule[] => ['PENJUALAN', 'JUALAN', 'PESANAN', 'ORDERAN', 'KOMISI', 'HONOR', 'PROYEK'].map((keyword) => ({ keyword, merchant: 'Hasil usaha', category: 'Hasil Usaha' }))
export const withBusiness = (list: Category[]): Category[] => [{ name: 'Hasil Usaha', kind: 'Pemasukan', limit: 0 }, ...list]

/** Rumah tangga yang sama, tetapi hidup dari usaha tanpa gaji. */
export function businessSample(now: Day, newId: () => string = () => crypto.randomUUID()): { book: Book; entries: Entry[] } {
  const { book, entries } = sampleData(now, newId)
  const first = addMonths(monthOf(now), -3), yesterday = addDays(now, -1)
  const list = entries.filter((e) => e.category !== 'Gaji')
  ORDERS.forEach((total, i) => {
    for (const [d, part] of PARTS) {
      const date = dayOf(addMonths(first, i), d)
      if (date <= now) list.push({ id: newId(), type: 'income', amount: Math.round(total * part), category: 'Hasil Usaha', counterparty: 'Pesanan katering', note: 'PESANAN KATERING', date, createdAt: `${date}T09:00:00.000Z` })
    }
  })
  return {
    entries: list,
    book: {
      ...book, incomes: [], rules: [...businessRules(), ...book.rules],
      categories: withBusiness(book.categories).map((c) => (c.kind === 'Pemasukan' ? { ...c, limit: c.name === 'Hasil Usaha' ? Math.min(...ORDERS) : 0 } : c)),
      settings: {
        ...book.settings, incomeMode: 'tidak-tentu', debtExtra: 0, assumptions: { ...book.settings.assumptions, emergencyMonths: 6 },
        balance: { amount: 5_400_000, date: yesterday, at: `${yesterday}T23:59:59.000Z` },
      },
    },
  }
}

/** Contoh dibuka di tanggal mana pun: belanja lentur bulan ini dipangkas dari yang terbesar sampai sejalan dengan harinya. */
export function onPace(book: Book, entries: readonly Entry[], now: Day): Entry[] {
  const kinds = new Map(book.categories.map((c) => [c.name, c.kind])), m = monthOf(now)
  const list = entries.filter((e) => e.date !== now || e.type === 'income' || e.billId)
  const spent = list.filter((e) => e.type === 'expense' && !e.billId && monthOf(e.date) === m && FLEXIBLE.includes(kinds.get(e.category)!)).sort((a, b) => b.amount - a.amount)
  const goal = (limitTotal(book.categories, FLEXIBLE) * (dateNumber(now) - 1)) / monthLength(m) * 0.95
  let total = spent.reduce((a, e) => a + e.amount, 0)
  const cut = new Set<string>()
  for (const e of spent) if (total > goal) { total -= e.amount; cut.add(e.id) }
  return list.filter((e) => !cut.has(e.id))
}
