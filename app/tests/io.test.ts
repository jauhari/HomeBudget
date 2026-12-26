import { describe, expect, it } from 'vitest'
import { ASSUMPTIONS, buildLedger, buildPlan, matchRule } from '../src/lib/calc'
import { fromBackup, toBackup, toXlsx } from '../src/lib/backup'
import { keywordFrom, parseAmount, parseDate, parseStatement } from '../src/lib/parse'
import { defaultCategories, defaultRules, sampleData } from '../src/lib/sample'
import type { Entry } from '../src/lib/types'

const NOW = '2026-12-26'
const read = (t: string, have: Entry[] = []) => parseStatement(t, NOW, defaultRules(), defaultCategories(), have)
const short = (t: string) => read(t).rows.map((r) => [r.date, r.note, r.type, r.amount, r.category])

describe('angka dan tanggal', () => {
  it.each([['25.000', 25000], ['25,000.00', 25000], ['25.000,50', 25000.5], ['Rp 1.250.000', 1250000], ['-54990', -54990], ['(10.000)', -10000], ['abc', null], ['', null]])('jumlah %s', (t, n) => expect(parseAmount(t)).toBe(n))
  it.each([['2026-11-05', '2026-11-05'], ['05/11/2026', '2026-11-05'], ['5 Nov 2026', '2026-11-05'], ['05-Agu-26', '2026-08-05'], ['31/12', '2025-12-31'], ['24/12', '2026-12-24'], ['31/02/2026', null], ['PLN', null]])('tanggal %s', (t, d) => expect(parseDate(t, NOW)?.date ?? null).toBe(d))
})

describe('mutasi rekening', () => {
  it('tabel dari workbook (tab, tanpa judul)', () => {
    expect(short('01/11/2026\tTRSF SEWA RUMAH\t2.200.000\t\n25/11/2026\tGAJI PT CONTOH\t\t9.000.000')).toEqual([
      ['2026-11-01', 'TRSF SEWA RUMAH', 'expense', 2200000, 'Sewa Rumah'], ['2026-11-25', 'GAJI PT CONTOH', 'income', 9000000, 'Gaji']])
  })
  it('CSV dengan judul, kutip, dan saldo', () => {
    expect(short('Tanggal,Keterangan,Debit,Kredit,Saldo\n01/11/2026,"INDOMARET, CABANG 2","85,000.00","0.00","1,000,000.00"\n02/11/2026,CASHBACK,0.00,"5,000.00","1,005,000.00"')).toEqual([
      ['2026-11-01', 'INDOMARET, CABANG 2', 'expense', 85000, 'Belanja Dapur'], ['2026-11-02', 'CASHBACK', 'income', 5000, 'Pemasukan Lain']])
  })
  it('satu kolom jumlah dengan tanda DB/CR', () => {
    expect(short('Tanggal;Keterangan;Jumlah;Saldo\n01/11/2026;PLN;455.000,00 DB;9.000.000,00\n02/11/2026;TRANSFER MASUK;100.000,00 CR;9.100.000,00').map((r) => [r[2], r[3]])).toEqual([['expense', 455000], ['income', 100000]])
  })
  it('teks bebas: nomor referensi tidak dianggap jumlah', () => {
    expect(short('01/11 TRSF E-BANKING DB 0111/FTSCY/WS95031 SHOPEE 2,200,000.00 DB 5,000,000.00\n03/11 GOFOOD 54.000')).toEqual([
      ['2026-11-01', 'TRSF E-BANKING DB 0111/FTSCY/WS95031 SHOPEE', 'expense', 2200000, 'Belanja Online'], ['2026-11-03', 'GOFOOD', 'expense', 54000, 'Makan di Luar']])
  })
  it('baris yang tidak terbaca dilaporkan, bukan dibuang diam-diam', () => {
    const r = read('SALDO AWAL 1.000.000\n03/11 KOPI 20.000')
    expect([r.rows.length, r.skipped, r.rows[0]!.sure]).toEqual([1, ['SALDO AWAL 1.000.000'], false])
  })
  it.each([['QRIS WARUNG BU TINI 88123', 'WARUNG BU TINI'], ['TRSF E-BANKING DB 0111/FTSCY/WS95031 TOKO MAJU', 'TOKO MAJU'], ['TRF 123456', '']])('kata kunci dari %s', (n, k) => expect(keywordFrom(n)).toBe(k))
  it('kembar ditandai satu lawan satu', () => {
    const have: Entry = { id: 'a', type: 'expense', amount: 20000, category: '', counterparty: 'Kopi', note: '', date: '2026-11-03', createdAt: '' }
    expect(read('03/11 KOPI 20.000\n03/11 KOPI 20.000', [have]).rows.map((r) => r.duplicate)).toEqual([true, false])
  })
})

describe('cadangan dan ekspor', () => {
  const { book, entries } = sampleData(NOW)
  it('contoh digeser ke bulan ini dan tidak melewati hari ini', () => {
    expect(entries.every((e) => e.date <= NOW)).toBe(true)
    expect(entries.some((e) => e.date.startsWith('2026-12'))).toBe(true)
    expect(entries.filter((e) => e.billId).length).toBeGreaterThan(20)
    for (const e of entries) expect(matchRule(e.note, book.rules)?.category).toBe(e.category)
  })
  it('bolak-balik tanpa kehilangan data', () => expect(fromBackup(toBackup(book, entries))).toEqual({ book, entries }))
  it.each(['bukan json', '{}', '{"app":"homebudget","version":2,"book":{},"entries":[]}', '{"app":"homebudget","version":1,"book":{},"entries":[]}'])('menolak %s', (t) => expect(() => fromBackup(t)).toThrow())
  it('xlsx bisa ditulis', async () => {
    const plan = buildPlan({ ...book, settings: { ...book.settings, assumptions: ASSUMPTIONS } }, book.debts.map((d) => ({ ...d, balance: d.base })), [], '2026-12')
    const bytes = toXlsx(entries, buildLedger(entries, book.categories), plan, book)
    expect(String.fromCharCode(...bytes.slice(0, 2))).toBe('PK')
    const out = process.env.XLSX_OUT
    if (out) (await import('node:fs')).writeFileSync(out, bytes)
  })
})
