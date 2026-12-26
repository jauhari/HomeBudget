export const KINDS = ['Pemasukan', 'Tetap', 'Kebutuhan', 'Keinginan', 'Tak Terduga', 'Utang', 'Tabungan', 'Abaikan'] as const
export type Kind = (typeof KINDS)[number]
export type Flag = 'Langganan' | 'Biaya' | 'Bisa nego'

/** Bulan 'YYYY-MM'. */
export type Month = string
/** Tanggal 'YYYY-MM-DD', tanpa zona waktu. */
export type Day = string

export interface Category {
  name: string
  kind: Kind
  /** Batas (atau rencana pemasukan) per bulan. Utang dan Tabungan dihitung dari daftarnya. */
  limit: number
}

/** Kata kunci keterangan yang menentukan toko dan kategori. */
export interface Rule {
  keyword: string
  merchant: string
  category: string
  flag?: Flag
}

/** Id dibuat di perangkat (UUID) supaya catatan bisa dikirim ke server mana pun tanpa kembar. */
export interface Entry {
  id: string
  type: 'income' | 'expense'
  amount: number
  /** '' berarti belum dikategorikan. */
  category: string
  /** Toko, jasa, atau pemberi. */
  counterparty: string
  /** Keterangan asli, misalnya dari mutasi rekening. */
  note: string
  date: Day
  createdAt: string
  billId?: string
  debtId?: string
  goalId?: string
}

export interface Income {
  id: string
  name: string
  amount: number
  day: number
}

export interface Bill {
  id: string
  name: string
  category: string
  amount: number
  day: number
  canAutopay: boolean
  autopay: boolean
  /** Membayar tagihan ini ikut mengurangi saldo utang tersebut. */
  debtId?: string
}

export interface Debt {
  id: string
  name: string
  /** Saldo sebelum pembayaran yang tercatat di aplikasi. */
  base: number
  /** Bunga per tahun, 0.21 = 21%. */
  rate: number
  minimum: number
}

export interface Goal {
  id: string
  name: string
  /** Null pada dana darurat: targetnya dihitung dari biaya hidup. */
  target: number | null
  /** Terkumpul sebelum setoran yang tercatat di aplikasi. */
  base: number
  deadline: Month | null
  place: string
}

export type DebtMethod = 'avalanche' | 'snowball'

/** Cara uang masuk ke rumah. */
export type IncomeMode = 'tetap' | 'tidak-tentu' | 'campuran'

export interface Settings {
  /** Kosong pada data lama; artinya 'tetap'. */
  incomeMode?: IncomeMode
  debtExtra: number
  debtMethod: DebtMethod
  /** Saldo rekening harian pada sebuah waktu; catatan sesudahnya dihitung otomatis. */
  balance: { amount: number; date: Day; at: string } | null
  assumptions: Assumptions
  lastBackup: string | null
  sample: boolean
}

export interface Assumptions {
  cutNeeds: number
  cutWants: number
  surprise: number
  savingsTarget: number
  freeMoney: number
  emergencyMonths: number
  smallAmount: number
  smallTimes: number
  risePct: number
  riseMin: number
  halve: number
  buffer: number
  farFromPayday: number
  tolerance: number
}

export interface Book {
  categories: Category[]
  rules: Rule[]
  incomes: Income[]
  bills: Bill[]
  debts: Debt[]
  goals: Goal[]
  settings: Settings
}
