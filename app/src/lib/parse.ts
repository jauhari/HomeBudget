// Membaca mutasi rekening yang ditempel atau berkas CSV: tabel (tab, titik koma, koma) maupun teks bebas.
import { matchRule } from './calc'
import { monthLength } from './dates'
import type { Category, Day, Entry, Rule } from './types'

export interface ParsedRow {
  date: Day
  note: string
  amount: number
  type: Entry['type']
  /** false bila arah uang (masuk/keluar) hanya ditebak. */
  sure: boolean
  category: string
  counterparty: string
  /** Sudah ada catatan dengan tanggal, arah, dan jumlah yang sama. */
  duplicate: boolean
}
const GENERIC = /^(trsf|trf|transfer|tranfer|e-banking|banking|ebanking|db|cr|debit|debet|kredit|qris|qr|pembayaran|payment|pembelian|purchase|bayar|dari|ke|via|to|from|pt|cv|tgl|ref|no)$/i
/** Bagian nama yang akan muncul lagi bulan depan: rangkaian kata terpanjang tanpa nomor referensi. */
export function keywordFrom(note: string): string {
  let best = '', run: string[] = []
  for (const w of [...note.trim().split(/\s+/), '0']) {
    if (!/[\d/]/.test(w) && !GENERIC.test(w)) { run.push(w); continue }
    const text = run.join(' ')
    if (text.length > best.length) best = text
    run = []
  }
  return best.length >= 4 ? best : ''
}

export interface ParseResult { rows: ParsedRow[]; skipped: string[] }

const MONTH_WORDS = ['jan', 'feb', 'mar', 'apr', 'me[iy]|may', 'jun', 'jul', 'agu|aug|ags', 'sep', 'o[kc]t', 'nov', 'de[sc]'].map((p) => new RegExp(`^(?:${p})`, 'i'))
const DATE = /^\s*"?(?:(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})|(\d{1,2})[-/. ](\d{1,2}|[A-Za-z]{3,9})(?:[-/. ](\d{4}|\d{2})(?!\d))?)(?:[ T]\d{1,2}[:.]\d{2}(?:[:.]\d{2})?)?/

export function parseDate(text: string, now: Day): { date: Day; length: number } | null {
  const m = DATE.exec(text)
  if (!m) return null
  let y: number, mo: number, d: number
  if (m[1]) [y, mo, d] = [+m[1], +m[2]!, +m[3]!]
  else {
    d = +m[4]!
    mo = /\d/.test(m[5]!) ? +m[5]! : MONTH_WORDS.findIndex((r) => r.test(m[5]!)) + 1
    y = m[6] ? (m[6].length === 2 ? 2000 + +m[6] : +m[6]) : +now.slice(0, 4)
  }
  if (mo < 1 || mo > 12 || y < 1990 || y > 2100) return null
  const month = `${y}-${String(mo).padStart(2, '0')}`
  if (d < 1 || d > monthLength(month)) return null
  let date = `${month}-${String(d).padStart(2, '0')}`
  // Mutasi tanpa tahun yang jatuh di masa depan berasal dari tahun lalu.
  if (!m[1] && !m[6] && date > now) date = `${y - 1}${date.slice(4)}`
  return { date, length: m[0].length }
}

/** Menerima 25.000 / 25,000.00 / 25.000,00 / Rp 25.000 / -25000 / (25.000). Null bila bukan angka. */
export function parseAmount(text: string): number | null {
  let t = text.replace(/^"|"$/g, '').replace(/rp\.?|idr/i, '').replace(/\s/g, '').replace(/\u2212/g, '-')
  const negative = /^-|-$|^\(.*\)$/.test(t)
  t = t.replace(/[-+()]/g, '')
  if (!/^\d[\d.,]*$/.test(t)) return null
  const cents = /[.,](\d{1,2})$/.exec(t)
  const whole = (cents ? t.slice(0, -cents[0].length) : t).replace(/[.,]/g, '')
  const n = Number(whole) + (cents ? Number(`0.${cents[1]}`) : 0)
  return Number.isFinite(n) ? (negative ? -n : n) : null
}

function cells(line: string, sep: string): string[] {
  const out: string[] = []
  let cur = '', quoted = false
  for (const ch of line) {
    if (ch === '"') quoted = !quoted
    else if (ch === sep && !quoted) { out.push(cur.trim()); cur = '' }
    else cur += ch
  }
  return [...out, cur.trim()]
}

const HEAD = {
  date: /^(tanggal|tgl|date|waktu)/i,
  note: /(keterangan|uraian|deskripsi|description|transaksi|berita|remark|catatan)/i,
  out: /(debit|debet|keluar|withdraw|^db$)/i,
  in: /(kredit|credit|masuk|deposit|^cr$)/i,
  amount: /(jumlah|nominal|amount|mutasi)/i,
  category: /^(koreksi )?kategori/i,
}
const MARK_OUT = /\b(DB|DEBIT|DEBET|D)\b/, MARK_IN = /\b(CR|KREDIT|CREDIT|K|C)\b/
const MONEY = /(?:rp\.?\s?)?-?\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?(?!\d)/gi

interface Raw { date: Day; note: string; amount: number; type: Entry['type'] | null; category?: string }

export function parseStatement(text: string, now: Day, rules: readonly Rule[], categories: readonly Category[], existing: readonly Entry[]): ParseResult {
  const lines = text.split(/\r?\n/).filter((l) => l.trim())
  const sep = ['\t', ';', ','].find((s) => lines.filter((l) => cells(l, s).length >= 3).length > lines.length / 2) ?? null
  let head: Partial<Record<keyof typeof HEAD, number>> | null = null
  const raws: Raw[] = [], skipped: string[] = []

  for (const line of lines) {
    const row = sep ? cells(line, sep) : null
    if (row && !head && !row.some((c) => parseDate(c, now)) && row.some((c) => HEAD.date.test(c))) {
      head = {}
      for (const k of Object.keys(HEAD) as (keyof typeof HEAD)[]) {
        const i = row.findIndex((c, j) => HEAD[k].test(c) && !/saldo|balance/i.test(c) && !Object.values(head!).includes(j))
        if (i >= 0) head[k] = i
      }
      continue
    }
    const raw = row ? fromCells(row, head, now) : fromText(line, now)
    if (raw && raw.amount > 0) raws.push(raw)
    else skipped.push(line.trim())
  }

  const kind = new Map(categories.map((c) => [c.name, c.kind]))
  const have = new Map<string, number>()
  const key = (x: { date: string; type: string; amount: number }) => `${x.date}|${x.type}|${x.amount}`
  for (const e of existing) have.set(key(e), (have.get(key(e)) ?? 0) + 1)

  const rows = raws.map((r): ParsedRow => {
    const rule = matchRule(r.note, rules)
    const category = r.category && kind.has(r.category) ? r.category : rule && kind.has(rule.category) ? rule.category : ''
    const type = r.type ?? (kind.get(category) === 'Pemasukan' ? 'income' : 'expense')
    const k = key({ ...r, type }), left = have.get(k) ?? 0
    if (left) have.set(k, left - 1)
    return { date: r.date, note: r.note, amount: r.amount, type, sure: r.type !== null, category, counterparty: rule?.merchant ?? (keywordFrom(r.note) || r.note).slice(0, 40), duplicate: left > 0 }
  })
  return { rows, skipped }
}

function fromCells(row: string[], head: Partial<Record<keyof typeof HEAD, number>> | null, now: Day): Raw | null {
  const di = head?.date ?? row.findIndex((c) => parseDate(c, now))
  const date = parseDate(row[di] ?? '', now)?.date
  if (!date) return null
  const at = (i: number | undefined) => (i === undefined ? '' : (row[i] ?? ''))
  const num = (i: number | undefined) => parseAmount(at(i)) ?? 0
  if (head && (head.out !== undefined || head.in !== undefined || head.amount !== undefined)) {
    const note = at(head.note) || 'Tanpa keterangan', category = at(head.category) || undefined
    const out = Math.abs(num(head.out)), inn = Math.abs(num(head.in))
    if (out || inn) return { date, note, category, amount: out || inn, type: out ? 'expense' : 'income' }
    const cell = at(head.amount)
    const amount = parseAmount(cell.replace(/[A-Za-z]+\.?$/, '')) ?? 0
    const marks = row.join(' ').toUpperCase()
    return { date, note, category, amount: Math.abs(amount), type: amount < 0 ? 'expense' : direction(cell.toUpperCase()) ?? direction(marks) }
  }
  // Tanpa judul kolom: Tanggal, Keterangan, Keluar, Masuk (urutan yang sama dengan workbook).
  const note = row.filter((c, i) => i !== di && /[A-Za-z]{2}/.test(c)).sort((a, b) => b.length - a.length)[0] ?? 'Tanpa keterangan'
  const ni = row.indexOf(note)
  const after = row.slice(Math.max(di, ni) + 1)
  const nums = after.map(parseAmount)
  if (after.length >= 2 && (after[0] === '' || nums[0] !== null) && (after[1] === '' || nums[1] !== null)) {
    const out = Math.abs(nums[0] ?? 0), inn = Math.abs(nums[1] ?? 0)
    if (out || inn) return { date, note, amount: out || inn, type: out ? 'expense' : 'income' }
  }
  const amount = nums.find((n) => n !== null) ?? 0
  return { date, note, amount: Math.abs(amount), type: amount < 0 ? 'expense' : direction(after.join(' ').toUpperCase()) }
}

function direction(marks: string): Entry['type'] | null {
  return MARK_OUT.test(marks) ? 'expense' : MARK_IN.test(marks) ? 'income' : null
}

function fromText(line: string, now: Day): Raw | null {
  const d = parseDate(line, now)
  if (!d) return null
  const rest = line.slice(d.length)
  let found = [...rest.matchAll(MONEY)].map((m) => ({ text: m[0], at: m.index! }))
  if (!found.length) found = [...rest.matchAll(/(?<![\w/.-])-?\d{4,}(?:[.,]\d{2})?(?![\w/.-])/g)].map((m) => ({ text: m[0], at: m.index! })).slice(-1)
  const first = found[0]
  if (!first) return null
  const amount = parseAmount(first.text) ?? 0
  const note = rest.slice(0, first.at).replace(/[\s:|-]+$/, '').trim() || 'Tanpa keterangan'
  const tail = rest.slice(first.at + first.text.length, found[1]?.at).toUpperCase()
  return { date: d.date, note, amount: Math.abs(amount), type: amount < 0 ? 'expense' : direction(tail) ?? direction(note.toUpperCase()) }
}
