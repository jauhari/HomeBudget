# HomeBudget, aplikasi ponsel

Aplikasi web yang bisa dipasang di layar utama (PWA). Rumusnya sama dengan workbook Excel di folder induk dan diuji
terhadap angka di `anggaran-rumah-contoh.xlsx`.

- **Cara uang masuk:** gaji tetap, tidak tentu (dagang, jasa, proyek), atau campuran. Tanpa gaji, jatah harian dihitung dari
  uang yang ada, tagihan 30 hari ke depan, dan pemasukan bulan sepi, dan aplikasi menyebut sampai tanggal berapa uangnya cukup.
- **Kalender:** berapa yang aman dibelanjakan hari ini, belanja per tanggal, tagihan dilingkari dan dicoret saat lunas.
- **Catat:** keypad besar, kategori terisi dari nama toko, bisa diurungkan.
- **Anggaran:** batas per kategori, pembagian uang, kebocoran, dan naskah menawar tagihan.
- **Rencana:** tagihan dan perkiraan saldo, pelunasan utang, tujuan tabungan.
- **Laporan:** laporan bulanan, skor 0-100, riwayat, dan usul batas baru.
- **Data:** tempel mutasi rekening atau CSV, ekspor Excel, cadangan dan pemulihan.

## Hitungan tanpa gaji

Patokannya **bulan sepi**: pemasukan terendah yang masuk akal, di luar modal usaha. Batas belanja dibuat dari angka itu.

- **Jatah hari ini** adalah yang terkecil dari dua angka: sisa batas belanja dibagi sisa hari, dan uang yang ada dibagi harinya
  setelah tiap tagihan 30 hari ke depan tertutup. Pemasukan bulan sepi dianggap datang rata mulai besok; kalau ternyata tidak
  datang, uang yang ada turun dan jatahnya ikut turun.
- **Cukup sampai tanggal** menghitung tanpa pemasukan baru sama sekali, paling jauh 90 hari. Pada mode campuran, gaji tetap dihitung.
- **Lebihan** di atas patokan ditawarkan ke dana darurat, tetapi hanya sebesar yang tidak mengganggu tagihan dan belanja 30 hari.
- Dana darurat menjadi 6 bulan (3 bulan kalau gajinya tetap).

Rumusnya di `planCash` (`src/lib/calc.ts`). Data dan cadangan lama tetap terbaca dan dianggap gaji tetap.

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
