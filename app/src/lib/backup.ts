import { monthReport, type Ledger, type Plan } from './calc'
import { monthTitle } from './dates'
import type { Book, Entry } from './types'
import { buildXlsx, type SheetData } from './xlsx'

export const toBackup = (book: Book, entries: readonly Entry[]): string =>
  JSON.stringify({ app: 'homebudget', version: 1, savedAt: new Date().toISOString(), book, entries })

/** Melempar Error dengan pesan siap tampil bila berkas tidak dikenali. */
export function fromBackup(text: string): { book: Book; entries: Entry[] } {
  let raw: { app?: string; version?: number; book?: Book; entries?: Entry[] }
  try { raw = JSON.parse(text) } catch { throw new Error('Berkas ini bukan cadangan HomeBudget. Pilih berkas .json yang diunduh dari menu Cadangan.') }
  if (raw?.app !== 'homebudget' || !raw.book || !Array.isArray(raw.entries)) throw new Error('Berkas ini bukan cadangan HomeBudget. Pilih berkas .json yang diunduh dari menu Cadangan.')
  if (raw.version !== 1) throw new Error('Cadangan ini dibuat oleh versi aplikasi yang lebih baru. Muat ulang aplikasi, lalu coba lagi.')
  const b = raw.book
  if (![b.categories, b.rules, b.incomes, b.bills, b.debts, b.goals].every(Array.isArray) || !b.settings?.assumptions) throw new Error('Isi cadangan tidak lengkap, jadi tidak dipulihkan. Coba berkas cadangan lain.')
  const good = (e: Entry) => !!e && typeof e.id === 'string' && Number.isFinite(e.amount) && e.amount > 0 && /^\d{4}-\d\d-\d\d$/.test(e.date) && (e.type === 'income' || e.type === 'expense')
  if (!raw.entries.every(good)) throw new Error('Ada catatan yang rusak di cadangan ini, jadi tidak dipulihkan. Coba berkas cadangan lain.')
  return { book: b, entries: raw.entries }
}

export function toXlsx(entries: readonly Entry[], ledger: Ledger, plan: Plan, book: Book): Uint8Array {
  const sorted = [...entries].sort((a, b) => a.date.localeCompare(b.date) || a.createdAt.localeCompare(b.createdAt))
  const months = [...ledger.keys()].sort()
  const total = (c: string, n: number, value: number) => ({ sum: `SUM(${c}2:${c}${n + 1})`, value })
  const add = (f: (e: Entry) => number) => sorted.reduce((a, e) => a + f(e), 0)
  const reports = months.map((m) => monthReport(ledger, m, plan.categories, book.settings.assumptions))
  const sheets: SheetData[] = [
    {
      // Lima kolom pertama sama dengan sheet Transaksi di workbook, jadi bisa langsung ditempel ke sana.
      name: 'Transaksi', widths: [12, 38, 14, 14, 24, 22], head: ['Tanggal', 'Keterangan', 'Keluar', 'Masuk', 'Kategori', 'Toko/jasa'],
      rows: [
        ...sorted.map((e) => [{ date: e.date }, e.note || e.counterparty, e.type === 'expense' ? e.amount : null, e.type === 'income' ? e.amount : null, e.category || 'Belum dikategorikan', e.counterparty]),
        ['Jumlah', null, total('C', sorted.length, add((e) => (e.type === 'expense' ? e.amount : 0))), total('D', sorted.length, add((e) => (e.type === 'income' ? e.amount : 0)))],
      ],
    },
    {
      name: 'Laporan', widths: [18, 14, 14, 14, 14, 14, 8], head: ['Bulan', 'Pemasukan', 'Pengeluaran', 'Tabungan', 'Bayar utang', 'Sisa kas', 'Skor'],
      rows: reports.map((r) => [monthTitle(r.month), r.income, r.spending, r.savings, r.debt, r.cash, r.score]),
    },
    {
      name: 'Anggaran', widths: [26, 14, 14, ...months.slice(-12).map(() => 14)], head: ['Kategori', 'Sifat', 'Batas per bulan', ...months.slice(-12).map(monthTitle)],
      rows: plan.categories.map((c) => [c.name, c.kind, c.limit, ...months.slice(-12).map((m) => ledger.get(m)?.net.get(c.name) ?? 0)]),
    },
  ]
  return buildXlsx(sheets)
}
