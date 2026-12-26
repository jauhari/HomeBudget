// Alur nyata di peramban terhadap hasil build. Jalankan: npm run build && npm run e2e
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { preview } from 'vite'

const { chromium } = createRequire(import.meta.url)('playwright')
const axe = readFileSync(new URL('../node_modules/axe-core/axe.min.js', import.meta.url), 'utf8')
const server = await preview({ preview: { port: 4180, strictPort: true } })
const URL_ = 'http://localhost:4180/'
const browser = await chromium.launch()
const NOW = new Date('2026-12-22T09:00:00')
const problems = []

async function open(options = {}) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, locale: 'id-ID', serviceWorkers: 'block', bypassCSP: true, ...options })
  context.setDefaultTimeout(8000)
  const page = await context.newPage()
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('console', (m) => m.type() === 'error' && problems.push(m.text()))
  await page.clock.setFixedTime(NOW)
  await page.goto(URL_)
  return page
}
const nav = (p, name) => p.getByRole('navigation').getByRole('button', { name, exact: true }).click()
const settled = (p) => p.waitForFunction(() => !document.querySelector('dialog'))
const count = (p) => p.evaluate(() => new Promise((ok) => { indexedDB.open('homebudget').onsuccess = (e) => { const r = e.target.result.transaction('entries').objectStore('entries').getAll(); r.onsuccess = () => ok(r.result.length) } }))
async function sample(p, who = /karyawan/) {
  await p.getByRole('button', { name: /data contoh/ }).click()
  await p.getByRole('button', { name: who }).click()
  await p.getByRole('navigation').waitFor()
  while (!(await count(p))) await p.waitForTimeout(20)
}
async function record(p, amount, text) {
  await nav(p, 'Catat')
  for (const k of amount) await p.locator('.pad').getByText(k, { exact: true }).click()
  await p.getByLabel('Toko atau keterangan').fill(text)
}
async function audit(p, where) {
  await p.waitForTimeout(400)
  await p.evaluate(axe)
  const found = await p.evaluate(() => window.axe.run({ runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }))
  assert.deepEqual(found.violations.map((v) => `${v.id}: ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`), [], `aksesibilitas ${where}`)
  const wide = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth)
  assert.ok(wide <= 0, `${where} melebar ${wide}px`)
}

const tests = {
  async 'mulai sendiri, catat, urungkan, dan tetap ada setelah dimuat ulang'() {
    const p = await open()
    await p.getByRole('button', { name: /uang saya/ }).click()
    await p.getByRole('button', { name: /Gaji tetap/ }).click()
    await p.getByLabel('Pemasukan rumah per bulan').fill('8000000')
    await p.getByRole('button', { name: 'Buat anggaran' }).click()
    await p.getByText('Hari ini masih aman belanja').waitFor()
    await record(p, '45000', 'gofood bakso')
    assert.equal(await p.getByRole('radio', { name: 'Makan di Luar' }).getAttribute('aria-checked'), 'true')
    await p.getByRole('button', { name: 'Simpan' }).click()
    await settled(p)
    await p.getByRole('button', { name: /GoFood/ }).waitFor()
    assert.equal(await count(p), 1)
    await p.reload()
    await p.getByRole('button', { name: /GoFood/ }).click()
    await p.getByRole('button', { name: 'Hapus', exact: true }).click()
    await settled(p)
    assert.equal(await count(p), 0)
    await p.getByRole('button', { name: 'Urungkan' }).click()
    await p.getByRole('button', { name: /GoFood/ }).waitFor()
    assert.equal(await count(p), 1)
  },
  async 'tanpa gaji: jatah dari uang yang ada, naik saat uang masuk, turun saat tagihan mendekat'() {
    const p = await open()
    await p.getByRole('button', { name: /uang saya/ }).click()
    await p.getByRole('button', { name: /Tidak tentu/ }).click()
    assert.equal(await p.getByLabel('Gajian tanggal').count(), 0)
    await p.getByRole('button', { name: 'Buat anggaran' }).click()
    await p.getByText('Isi perkiraan bulan paling sepi').waitFor()
    await p.getByLabel('Bulan paling sepi').fill('3000000')
    await p.getByRole('button', { name: 'Buat anggaran' }).click()
    // Uang yang ada belum diisi: diminta dulu, bukan ditebak.
    await p.getByRole('button', { name: 'Isi uang yang ada sekarang' }).click()
    await p.getByLabel(/Jumlah di rekening/).fill('300000')
    await p.getByRole('button', { name: 'Simpan' }).click()
    await settled(p)
    // Catatan berikutnya dibuat setelah saldo diisi.
    await p.clock.setFixedTime(new Date(NOW.getTime() + 60_000))
    const safe = async () => { await p.waitForTimeout(500); return Number((await p.locator('.answer b').innerText()).replace(/\D/g, '')) }
    const poor = await safe()
    // Batas lentur 41% dari 3 juta = 1,25 jt sebulan; uang 300 rb + 100 rb per hari cukup, jadi batas yang menentukan.
    assert.ok(poor > 0, `jatah ${poor}`)
    await nav(p, 'Rencana')
    await p.getByRole('button', { name: 'Tambah tagihan' }).click()
    await p.getByLabel('Nama').fill('Kontrakan')
    await p.getByLabel('Jumlah per bulan').fill('1000000')
    await p.getByLabel('Jatuh tempo tanggal').fill('25')
    await p.getByRole('radio', { name: 'Sewa Rumah' }).click()
    await p.getByRole('button', { name: 'Simpan' }).click()
    await settled(p)
    // Sampai tanggal 25 hanya 300 rb + 3 x 100 rb, tagihan 1 jt: kurang 400 rb.
    await p.getByText('Tagihan 25 Des kurang Rp400.000').waitFor()
    await nav(p, 'Kalender')
    assert.match(await p.locator('.answer h1').innerText(), /belum tertutup, kurang\s+Rp400\.000/)
    await nav(p, 'Catat')
    await p.getByRole('radio', { name: 'Masuk' }).click()
    assert.equal(await p.getByRole('radio', { name: 'Hasil Usaha' }).getAttribute('aria-checked'), 'true')
    for (const k of ['2', '000', '000']) await p.locator('.pad').getByText(k, { exact: true }).click()
    await p.getByRole('button', { name: 'Simpan' }).click()
    await p.getByText(/Jatah hari ini jadi Rp/).waitFor()
    await settled(p)
    assert.ok((await safe()) > 0)
    await p.getByText(/Uang yang ada Rp2\.300\.000\. Kalau tidak ada yang masuk, cukup sampai/).waitFor()
  },
  async 'dari gaji ke tidak tentu dan campuran: patokan diminta, bisa diurungkan, gaji tidak hilang'() {
    const p = await open()
    await sample(p)
    await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
    await p.getByRole('radio', { name: 'Tidak tentu' }).click()
    await p.getByLabel('Bulan paling sepi').fill('9000000')
    await p.getByRole('button', { name: 'Simpan', exact: true }).click()
    await p.waitForFunction(() => document.querySelectorAll('dialog').length === 1)
    await p.goBack()
    await settled(p)
    await nav(p, 'Rencana')
    assert.match(await p.getByRole('button', { name: /Patokan bulan sepi/ }).innerText(), /Rp9\.000\.000/)
    assert.equal(await p.getByText('Gaji A').count(), 0)
    await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
    await p.getByRole('radio', { name: 'Campuran' }).click()
    await p.getByLabel(/Di luar gaji/).fill('1000000')
    await p.getByRole('button', { name: 'Simpan', exact: true }).click()
    await p.waitForFunction(() => document.querySelectorAll('dialog').length === 1)
    await p.goBack()
    await settled(p)
    await p.getByRole('button', { name: /Gaji A/ }).click()
    await p.getByLabel('Jumlah per bulan').fill('10000000')
    await p.getByRole('button', { name: 'Simpan', exact: true }).click()
    await settled(p)
    assert.match(await p.getByRole('button', { name: /Patokan bulan sepi/ }).innerText(), /Rp1\.000\.000/, 'patokan tetap saat gaji diubah')
    await nav(p, 'Anggaran')
    await p.getByText('Pemasukan bulan sepi').waitFor()
    assert.ok(await p.getByText('Rp17.000.000', { exact: true }).count(), 'rencana = gaji 16 jt + patokan 1 jt')
    await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
    await p.getByRole('radio', { name: 'Gaji tetap' }).click()
    await p.goBack()
    await settled(p)
    await nav(p, 'Rencana')
    await p.getByRole('heading', { name: 'Gajian' }).waitFor()
  },
  async 'lebihan bulan ramai ditawarkan ke dana darurat'() {
    const p = await open()
    await p.clock.setFixedTime(new Date('2026-12-28T09:00:00'))
    await p.reload()
    await sample(p, /wiraswasta/)
    await nav(p, 'Rencana')
    const offer = p.getByRole('button', { name: 'Simpan ke Dana darurat' })
    await offer.click()
    const n = Number((await p.locator('.amount').innerText()).replace(/\D/g, ''))
    assert.ok(n > 0 && n <= 2_600_000, `usul ${n}`)
    await p.getByRole('button', { name: 'Simpan', exact: true }).click()
    await settled(p)
    assert.equal(await offer.count(), 0)
  },
  async 'jumlah kosong ditolak dengan pesan, bukan disimpan'() {
    const p = await open()
    await sample(p)
    const before = await count(p)
    await nav(p, 'Catat')
    await p.getByRole('button', { name: 'Simpan' }).click()
    await p.getByText('Isi jumlahnya dulu.').waitFor()
    assert.equal(await count(p), before)
  },
  async 'koreksi kategori diingat untuk toko yang sama'() {
    const p = await open()
    await sample(p)
    await record(p, '20000', 'warung bu tini')
    await p.getByRole('radio', { name: 'Kopi & Jajan' }).click()
    await p.getByText('Selalu pakai Kopi & Jajan untuk warung bu tini').waitFor()
    await p.getByRole('button', { name: 'Simpan' }).click()
    await settled(p)
    await record(p, '5000', 'Warung Bu Tini es teh')
    assert.equal(await p.getByRole('radio', { name: 'Kopi & Jajan' }).getAttribute('aria-checked'), 'true')
  },
  async 'tombol Kembali menutup lembar teratas saja'() {
    const p = await open()
    await sample(p)
    await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
    await p.getByRole('button', { name: 'Tempel mutasi rekening' }).click()
    await p.getByLabel('Isi mutasi').waitFor()
    await p.goBack()
    await p.waitForFunction(() => document.querySelectorAll('dialog').length === 1)
    await p.goBack()
    await settled(p)
    assert.equal(p.url().split('#')[0], URL_)
  },
  async 'tagihan lunas dicoret, mengurangi utang, dan bisa dibatalkan'() {
    const p = await open()
    await sample(p)
    await nav(p, 'Rencana')
    const box = p.getByRole('checkbox', { name: 'Paylater lunas' })
    await box.click()
    assert.equal(await box.getAttribute('aria-checked'), 'true')
    await p.getByRole('radio', { name: 'Utang' }).click()
    await p.getByRole('button', { name: /Paylater.*2\.100\.000/ }).waitFor()
    await nav(p, 'Kalender')
    await p.locator('[data-day="2026-12-27"] .struck').waitFor({ state: 'attached' })
    await nav(p, 'Rencana')
    await box.click()
    assert.equal(await box.getAttribute('aria-checked'), 'false')
  },
  async 'tempel mutasi: kembar tidak dobel, kategori terisi, bisa diurungkan'() {
    const p = await open()
    await sample(p)
    const before = await count(p)
    await nav(p, 'Laporan')
    await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
    await p.getByRole('button', { name: 'Tempel mutasi rekening' }).click()
    await p.getByLabel('Isi mutasi').fill('20/12/2026\tPLN PASCABAYAR\t455.000\t\n21/12/2026\tQRIS TOKO MAJU 99812\t32.000\t\n21/12/2026\tSHOPEE\t125.000\t')
    await p.getByRole('button', { name: 'Baca mutasi' }).click()
    await p.getByRole('button', { name: /TOKO MAJU/ }).click()
    await p.getByRole('radio', { name: 'Belanja Dapur' }).click()
    await p.getByRole('button', { name: 'Simpan 2 catatan' }).click()
    await p.waitForFunction(() => document.querySelectorAll('dialog').length === 1)
    assert.equal(await count(p), before + 2)
    await p.getByRole('button', { name: 'Urungkan' }).click({ force: true })
    await p.waitForTimeout(100)
    assert.equal(await count(p), before)
  },
  async 'cadangan: unduh, hapus semua, pulihkan'() {
    const p = await open({ hasTouch: false, isMobile: false })
    await sample(p)
    const before = await count(p)
    await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
    const [json] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: 'Buat cadangan' }).click()])
    const [xlsx] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: 'Ekspor ke Excel' }).click()])
    assert.equal(xlsx.suggestedFilename(), 'homebudget-2026-12-22.xlsx')
    await p.getByRole('button', { name: /Hapus data contoh/ }).click()
    await p.getByRole('button', { name: 'Hapus semua' }).click()
    await p.getByText('Pulihkan cadangan').waitFor()
    assert.equal(await count(p), 0)
    await p.locator('input[type=file]').setInputFiles({ name: 'salah.json', mimeType: 'application/json', buffer: Buffer.from('{}') })
    await p.getByText('Berkas ini bukan cadangan HomeBudget').waitFor()
    await p.locator('input[type=file]').setInputFiles(await json.path())
    await p.getByRole('navigation').waitFor()
    assert.equal(await count(p), before)
  },
  async 'jalan penuh tanpa internet'() {
    const p = await open({ serviceWorkers: 'allow', bypassCSP: false })
    await p.evaluate(() => navigator.serviceWorker.ready)
    await sample(p)
    await p.reload()
    await p.waitForFunction(() => !!navigator.serviceWorker.controller)
    await p.context().setOffline(true)
    await p.reload()
    for (const name of ['Anggaran', 'Rencana', 'Laporan', 'Kalender']) await nav(p, name)
    await record(p, '7000', 'parkir')
    await p.getByRole('button', { name: 'Simpan' }).click()
    await p.getByText('Tersimpan di 22 Des.').waitFor()
    assert.ok(await p.evaluate(() => document.fonts.check('16px Archivo')))
  },
  async 'aksesibilitas dan lebar layar, terang dan gelap'() {
    await Promise.all([['light', 390], ['dark', 390], ['light', 320], ['light', 1280]].map(async ([colorScheme, width]) => {
      const p = await open({ colorScheme, viewport: { width, height: 844 }, isMobile: width < 900, hasTouch: width < 900 })
      const at = (s) => `${s} ${colorScheme} ${width}`
      await audit(p, at('awal'))
      await p.getByRole('button', { name: /uang saya/ }).click()
      await audit(p, at('cara'))
      await p.getByRole('button', { name: /Campuran/ }).click()
      await audit(p, at('isi'))
      await p.getByRole('button', { name: 'Kembali' }).click()
      await p.getByRole('button', { name: 'Kembali' }).click()
      await sample(p, width === 320 || colorScheme === 'dark' ? /wiraswasta/ : /karyawan/)
      for (const name of ['Kalender', 'Anggaran', 'Rencana', 'Laporan']) { await nav(p, name); await audit(p, at(name)) }
      await nav(p, 'Rencana')
      for (const name of ['Utang', 'Tabungan']) { await p.getByRole('radio', { name }).click(); await audit(p, at(name)) }
      await nav(p, 'Catat')
      await audit(p, at('Catat'))
      await p.goBack()
      await settled(p)
      await p.getByRole('button', { name: 'Data dan pengaturan' }).click()
      await audit(p, at('Pengaturan'))
    }))
  },
}

const only = process.argv[2]
const results = await Promise.allSettled(Object.entries(tests).filter(([n]) => !only || n.includes(only)).map(async ([name, run]) => {
  try { await run(); console.log(`lulus  ${name}`) } catch (e) { console.log(`GAGAL  ${name}\n       ${String(e.message).split('\n').slice(0, 12).join('\n       ')}`); throw e }
}))
if (problems.length) console.log('Galat konsol:', problems)
await browser.close()
await server.close()
process.exit(results.some((r) => r.status === 'rejected') || problems.length ? 1 : 0)
