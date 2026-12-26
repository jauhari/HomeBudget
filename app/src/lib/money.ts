const group = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 })

export const digits = (n: number): string => group.format(Math.round(Math.abs(n)))
export const rupiah = (n: number): string => `${Math.round(n) < 0 ? '\u2212' : ''}Rp${digits(n)}`

/** Singkat untuk ruang sempit: 372rb, 1,2jt. */
export function brief(n: number): string {
  const a = Math.abs(n)
  const sign = n < 0 ? '\u2212' : ''
  if (a >= 999_500) return `${sign}${(a / 1e6).toFixed(a >= 9_950_000 ? 0 : 1).replace('.', ',').replace(',0', '')}jt`
  if (a >= 1000) return `${sign}${Math.round(a / 1000)}rb`
  return `${sign}${Math.round(a)}`
}

export const percent = (x: number, decimals = 0): string => `${(x * 100).toFixed(decimals).replace('.', ',')}%`
