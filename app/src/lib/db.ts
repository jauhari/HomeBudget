// Penyimpanan di perangkat (IndexedDB). Tidak ada data yang dikirim ke mana pun.
import type { Book, Entry } from './types'

let opening: Promise<IDBDatabase> | null = null
const open = () => (opening ??= new Promise((ok, fail) => {
  const r = indexedDB.open('homebudget', 1)
  r.onupgradeneeded = () => {
    r.result.createObjectStore('entries', { keyPath: 'id' })
    r.result.createObjectStore('kv')
  }
  r.onsuccess = () => ok(r.result)
  r.onerror = () => fail(r.error)
}))

async function write(run: (entries: IDBObjectStore, kv: IDBObjectStore) => void): Promise<void> {
  const db = await open()
  return new Promise((ok, fail) => {
    const tx = db.transaction(['entries', 'kv'], 'readwrite')
    run(tx.objectStore('entries'), tx.objectStore('kv'))
    tx.oncomplete = () => ok()
    tx.onerror = tx.onabort = () => fail(tx.error)
  })
}

export async function load(): Promise<{ book: Book | null; entries: Entry[] }> {
  const db = await open()
  return new Promise((ok, fail) => {
    const tx = db.transaction(['entries', 'kv'])
    const e = tx.objectStore('entries').getAll(), b = tx.objectStore('kv').get('book')
    tx.oncomplete = () => ok({ entries: e.result, book: b.result ?? null })
    tx.onerror = () => fail(tx.error)
  })
}

export const putEntries = (list: readonly Entry[]) => write((s) => list.forEach((e) => s.put(e)))
export const dropEntries = (ids: readonly string[]) => write((s) => ids.forEach((id) => s.delete(id)))
export const putBook = (book: Book) => write((_, kv) => kv.put(book, 'book'))
export const replaceAll = (book: Book | null, entries: readonly Entry[]) => write((s, kv) => {
  s.clear()
  kv.clear()
  entries.forEach((e) => s.put(e))
  if (book) kv.put(book, 'book')
})
