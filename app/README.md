# HomeBudget, aplikasi ponsel

Aplikasi web yang bisa dipasang di layar utama (PWA). Rumusnya sama dengan workbook Excel di folder induk dan diuji
terhadap angka di `anggaran-rumah-contoh.xlsx`.

- **Kalender:** berapa yang aman dibelanjakan hari ini, belanja per tanggal, tagihan dilingkari dan dicoret saat lunas.
- **Catat:** keypad besar, kategori terisi dari nama toko, bisa diurungkan.
- **Anggaran:** batas per kategori, pembagian uang, kebocoran, dan naskah menawar tagihan.
- **Rencana:** tagihan dan perkiraan saldo, pelunasan utang, tujuan tabungan.
- **Laporan:** laporan bulanan, skor 0-100, riwayat, dan usul batas baru.
- **Data:** tempel mutasi rekening atau CSV, ekspor Excel, cadangan dan pemulihan.

## Data

Semua data disimpan di perangkat (IndexedDB). Tidak ada akun, server, atau pelacak; kebijakan keamanan halaman
melarang sambungan ke situs lain. Karena itu cadangan adalah tanggung jawab pengguna: menu Data dan pengaturan.
Setiap catatan memakai UUID yang dibuat di perangkat, supaya kelak bisa disinkronkan tanpa kembar.

Belum ada: anggaran bersama dua orang (sheet Bersama), beberapa dompet, dan pengingat saat aplikasi tertutup.

## Menjalankan

```sh
npm install
npm run dev      # pengembangan
npm test         # mesin hitung, pembaca mutasi, cadangan, ekspor
npm run build    # hasil statis di dist/, bisa dipasang di hosting mana pun yang memakai HTTPS
npm run e2e      # alur di peramban, offline, aksesibilitas (butuh Playwright)
```

Keputusan desain ada di [DESIGN.md](DESIGN.md). Huruf: Archivo, lisensi OFL (`public/archivo-OFL.txt`).
