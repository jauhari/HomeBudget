// Data contoh yang sama dengan workbook, digeser supaya bulan terakhirnya adalah bulan ini.
import data from './sample.json'
import { ASSUMPTIONS, buildLedger, matchRule, suggestLimits } from './calc'
import { addMonths, dateNumber, dayOf, monthOf, monthsBetween } from './dates'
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
