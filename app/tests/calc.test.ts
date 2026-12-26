import { describe, expect, it } from 'vitest'
import answers from './answers.json'
import { ASSUMPTIONS as A, adviseBill, balanceNeeded, buildLedger, buildPlan, findLeaks, forecast, kindTotal, limitTotal, mainPayday, matchRule, monthReport, payOff, planCash, suggestLimits, transferDay, upcoming } from '../src/lib/calc'
import { pasaran } from '../src/lib/dates'
import { businessSample, onPace, sampleData } from '../src/lib/sample'

let n = 0
const { book, entries } = sampleData('2026-11-30', () => `id-${n++}`)
const ledger = buildLedger(entries, book.categories)
const debts = book.debts.map((d) => ({ ...d, balance: d.base }))
const goals = book.goals.map((g) => ({ ...g, saved: g.base }))
const plan = buildPlan(book, debts, goals, '2026-12')
const m = (s: unknown) => (s ? String(s).slice(0, 7) : null)

describe('angka sama dengan anggaran-rumah-contoh.xlsx', () => {
  it('batas per kategori', () => {
    expect(Object.fromEntries(plan.categories.map((c) => [c.name, c.limit]))).toEqual(answers.batas)
  })
  it('kartu rencana', () => {
    expect({ pemasukan: plan.income, batas: plan.spending, utang: plan.debt, tabungan: plan.savings, sisa: plan.rest, target: plan.savingsTarget }).toEqual(answers.kartu)
  })
  it('kebocoran dan tagihan yang bisa dinego', () => {
    const { leaks, nego } = findLeaks(entries, ledger, '2026-11', book.categories, book.rules, A)
    const key = answers.bocor as (string | number)[][]
    expect(leaks.map((x) => [x.merchant, x.type, ...x.months, x.cut ? 'Potong hari ini' : 'Batasi'])).toEqual(key.map((r) => [r[0], r[1], r[2], r[3], r[4], r[7]]))
    leaks.forEach((x, i) => {
      expect(x.yearly).toBeCloseTo(key[i]![6] as number, 2)
      expect(x.saving).toBeCloseTo(key[i]![8] as number, 2)
      expect(x.rise).toBeCloseTo(key[i]![5] as number, 9)
    })
    expect(nego.map((x) => [x.merchant, x.amount])).toEqual(answers.nego)
  })
  it('kalender tagihan', () => {
    const payday = mainPayday(book.incomes)
    const f = {
      month: '2026-12', fromDay: 1, balance: 12_000_000, incomes: book.incomes, bills: book.bills, transferDay: transferDay(payday),
      transfer: plan.savings + book.settings.debtExtra, daily: limitTotal(plan.categories, ['Kebutuhan', 'Keinginan', 'Tak Terduga']) / 31,
    }
    expect([payday, f.transferDay, balanceNeeded(f, A.buffer)]).toEqual([answers.tagihan.gajian, answers.tagihan.transfer, answers.tagihan.butuh])
    forecast(f).forEach((x, i) => expect(x).toBeCloseTo(answers.tagihan.saldo[i]!, 3))
    const text = book.bills.map((b) => {
      const s = adviseBill(b, book.incomes, A)
      return (s.moveTo ? `Minta geser ke tanggal ${s.moveTo}. ` : '') + (s.enableAutopay ? 'Aktifkan autopay.' : '') || 'Sudah baik'
    })
    expect(text).toEqual(answers.tagihan.saran)
  })
  it('tujuan tabungan', () => {
    expect(plan.goals.map((g) => [g.goal.name, g.target, g.order, g.needed, g.deposit, g.reachedAt, g.status]))
      .toEqual(answers.tujuan.map((r) => [r[0], r[1], r[2], r[4], r[5], m(r[6]), r[7]]))
  })
  it('pelunasan utang', () => {
    const plans = (['snowball', 'avalanche', 'minimum'] as const).map((x) => payOff(debts, x, 400_000, '2026-12'))
    expect(plans.map((p) => [p.interest, p.months, p.freeAt])).toEqual(answers.utang.map((r) => [r[1], r[2], m(r[3])]))
    expect(plans[1]!.order.map((o) => o.name).join(' > ')).toBe(answers.urutan)
    for (const [name, ...free] of answers.lunas) expect(plans.map((p) => p.order.find((o) => o.name === name)!.freeAt)).toEqual(free.map(m))
    expect(plans[1]!.left).toEqual(answers.sisaUtang.slice(0, plans[1]!.left.length))
  })
  it('cek bulanan dan skor', () => {
    const r = monthReport(ledger, '2026-11', plan.categories, A)
    expect([r.score, r.cash]).toEqual([answers.skor, answers.sisaKas])
    const key = new Map(answers.cek.map((x) => [x[0], x.slice(1)]))
    for (const row of r.rows) expect([row.name, row.plan, row.actual, row.status, row.proposal]).toEqual([row.name, ...key.get(row.name)!])
  })
})

describe('kasus tepi', () => {
  it('buku kosong tidak menghasilkan NaN atau pembagian nol', () => {
    const empty = buildLedger([], book.categories)
    const zero = { ...book, categories: book.categories.map((c) => ({ ...c, limit: 0 })), settings: { ...book.settings, debtExtra: 0 } }
    const p = buildPlan(zero, [], [], '2026-12')
    expect(Object.values(p).filter((x) => typeof x === 'number').every(Number.isFinite)).toBe(true)
    expect(monthReport(empty, '2026-12', p.categories, A).hasData).toBe(false)
    expect(payOff([], 'avalanche', 0, '2026-12').months).toBe(0)
    expect(findLeaks([], empty, '2026-12', book.categories, book.rules, A).leaks).toEqual([])
    expect([...suggestLimits(empty, [], book.categories, A).values()].every((x) => x === 0)).toBe(true)
  })
  it('cicilan yang tidak menutup bunga dilaporkan tidak lunas', () => {
    const p = payOff([{ id: 'x', name: 'X', base: 1e7, balance: 1e7, rate: 0.36, minimum: 100_000 }], 'minimum', 0, '2026-12')
    expect([p.months, p.freeAt, p.order[0]!.freeAt]).toEqual([null, null, null])
  })
  it('pengembalian dana mengurangi kategori', () => {
    const base = { category: 'Belanja Online', counterparty: 'Shopee', note: '', date: '2026-11-01', createdAt: '' }
    const l = buildLedger([{ ...base, id: '1', type: 'expense', amount: 100 }, { ...base, id: '2', type: 'income', amount: 30 }], book.categories)
    expect(l.get('2026-11')!.net.get('Belanja Online')).toBe(70)
  })
  it('kata kunci terpanjang menang', () => {
    expect(matchRule('gofood warung tegal', book.rules)?.merchant).toBe('GoFood')
    expect(matchRule('xyz', book.rules)).toBeNull()
  })
  it('hari pasaran', () => {
    // Proklamasi: Jumat Legi. Kelahiran Soekarno: Kamis Pon.
    expect([pasaran('1945-08-17'), pasaran('1901-06-06')]).toEqual(['Legi', 'Pon'])
  })
})

describe('penghasilan tidak tentu', () => {
  const none = { today: '2026-12-22', cash: 3_000_000, lean: 0, daily: 100_000, salaries: [], dues: [] }
  const bill = (day: number, amount: number) => ({ id: `b${day}`, name: 'x', category: 'Sewa Rumah', amount, day, canAutopay: false, autopay: false })
  it('tanpa pemasukan dan tagihan: uang dibagi rata 30 hari', () => {
    const p = planCash(none)
    expect([p.safe, p.short, p.spare, p.lastDay]).toEqual([100_000, 0, 0, '2027-01-20'])
  })
  it('tagihan dekat menahan jatah walau pemasukan bulan sepi menyusul', () => {
    // 1 Januari adalah hari ke-11: 3 jt + 10 hari x 100 rb - 2,9 jt = 1,1 jt untuk 11 hari.
    const p = planCash({ ...none, lean: 3_000_000, dues: [{ day: '2027-01-01', amount: 2_900_000 }] })
    expect(p.safe).toBeCloseTo(100_000, 6)
    expect(p.short).toBe(0)
  })
  it('tagihan yang tidak tertutup dilaporkan jumlah dan tanggalnya', () => {
    const p = planCash({ ...none, cash: 500_000, dues: [{ day: '2027-01-01', amount: 2_000_000 }] })
    expect([p.short, p.shortDay, p.spare]).toEqual([1_500_000, '2027-01-01', 0])
    expect(p.safe).toBeLessThan(0)
  })
  it('uang yang habis hari ini juga berarti hari terakhir kemarin; banyak uang berarti tanpa batas', () => {
    expect(planCash({ ...none, cash: 50_000 }).lastDay).toBe('2026-12-21')
    expect(planCash({ ...none, cash: 90 * 100_000 }).lastDay).toBeNull()
  })
  it('gaji pada campuran masuk di tanggalnya, dan gaji hari ini tidak dihitung dua kali', () => {
    const gaji = { id: 'g', name: 'Gaji', amount: 3_000_000, day: 25 }
    expect(planCash({ ...none, cash: 400_000, salaries: [gaji] }).lastDay).toBe('2027-02-23')
    expect(planCash({ ...none, today: '2026-12-25', cash: 0, salaries: [gaji] }).lastDay).toBe('2026-12-24')
  })
  it('daftar tagihan: terlambat jatuh hari ini, tanggal 31 mengikuti akhir bulan, yang lunas dilewati', () => {
    const list = [bill(5, 100), bill(31, 200), bill(28, 300)]
    const paid = (b: { day: number }, m: string) => b.day === 28 && m === '2027-01'
    expect(upcoming(list, '2027-01-20', 45, paid)).toEqual([
      { day: '2027-01-20', amount: 100 }, { day: '2027-01-31', amount: 200 },
      { day: '2027-02-05', amount: 100 }, { day: '2027-02-28', amount: 200 }, { day: '2027-02-28', amount: 300 },
      { day: '2027-03-05', amount: 100 },
    ])
  })
})

describe('data contoh', () => {
  it('sisa jatah bulan ini positif di tanggal mana pun dibuka, untuk karyawan dan wiraswasta', () => {
    for (const make of [sampleData, businessSample]) for (let d = 1; d <= 31; d++) {
      const now = `2026-12-${String(d).padStart(2, '0')}`, s = make(now)
      const flex = ['Kebutuhan', 'Keinginan', 'Tak Terduga'] as const
      const l = buildLedger(onPace(s.book, s.entries, now), s.book.categories)
      expect(kindTotal(l, '2026-12', s.book.categories, flex), now).toBeLessThan(limitTotal(s.book.categories, flex))
    }
  })
})
