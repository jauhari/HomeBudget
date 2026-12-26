# HomeBudget

Anggaran rumah tangga dalam satu file berumus untuk Excel atau Google Sheets, bahasa Indonesia dan Rupiah. Tempel mutasi rekening, sisanya terhitung sendiri.

| File | Isi |
|---|---|
| `anggaran-rumah-kosong.xlsx` | Untuk Anda isi |
| `anggaran-rumah-contoh.xlsx` | Data keluarga fiktif, untuk melihat cara kerjanya |
| [`app/`](app/README.md) | Aplikasi ponsel (PWA) dengan rumus yang sama; data hanya di perangkat Anda |
| `docs/prompts.md` | 7 prompt Claude yang menjadi dasar workbook ini |

> **Repo ini publik.** Jangan commit file yang sudah berisi data asli. Simpan di folder `pribadi/` (sudah diabaikan git) atau di luar repo.

## Mulai

1. Salin `anggaran-rumah-kosong.xlsx` ke `pribadi/`.
2. **Pengaturan**: isi bulan dasar, yaitu awal dari 3 bulan mutasi Anda.
3. **Transaksi**: tempel tanggal, keterangan, keluar, masuk (maksimal 2.000 baris). Hapus nomor rekening dulu.
4. **Petunjuk**: lihat bagian Pemeriksaan data. Tambahkan kata kunci yang belum dikenal di **Kamus**.
5. Isi sel krem di **Utang**, **Tagihan**, dan **Tabungan**.

Tiap akhir bulan, tempel mutasi baru di bawah yang lama, majukan "Bulan yang dicek", lalu buka **Dasbor** dan **Laporan**.

## Memakai di Google Sheets

1. Unggah `anggaran-rumah-kosong.xlsx` ke Google Drive, klik kanan, lalu **Buka dengan > Google Spreadsheet**.
2. Di **File > Setelan**, ubah lokal menjadi **Indonesia** sebelum mengisi data. Tanpa ini, 05/12/2026 bisa terbaca 12 Mei, nama bulan tampil dalam bahasa Inggris, dan ribuan dipisah koma.
3. Lanjutkan langkah 2-5 di atas. Kalau ingin mengisi berdua, bagikan file dari tombol **Bagikan**.

## Isi

| Sheet | Hasil |
|---|---|
| Dasbor | Angka utama, dua grafik, pengeluaran terbesar, posisi keuangan |
| Laporan | Laporan realisasi anggaran: kode akun, subtotal, selisih, sisa kas; satu halaman A4 |
| Anggaran | Batas per kategori, target tabungan, urutan pelunasan utang |
| Kebocoran | 10 kebocoran terbesar, biaya setahun, naskah menelepon |
| Tagihan | Saldo harian, saran geser tanggal, pengingat 7 hari sebelumnya |
| Tabungan | Setoran per tujuan, dan setoran kalau bulan seret |
| Utang | Snowball vs avalanche, jadwal, tanggal lunas |
| CekBulanan | Rencana vs realisasi, satu perbaikan, skor 0-100 |
| Bersama | Pembagian 50:50 atau sesuai gaji, uang pribadi, patungan |

Format angka mengikuti kebiasaan akuntansi: minus dalam kurung, nol ditulis strip, Rp hanya di ringkasan dan total, garis ganda di bawah total akhir. Sheet hitungan disembunyikan.

Semua asumsi (potongan 5% dan 20%, dana darurat 3 bulan, dan lainnya) ada di **Pengaturan** dan bisa diubah.

## Batasan

- Bunga utang dihitung efektif per bulan. Untuk bunga flat, isi bunga efektifnya.
- Maksimal 6 utang, 15 tagihan, 6 tujuan tabungan.
- Kebocoran hanya membaca toko/jasa yang ada di Kamus.
- Ini alat bantu hitung, bukan nasihat keuangan profesional.

## Mengubah workbook

Butuh Python 3.12+ dan `openpyxl`; tes juga butuh `pytest` dan LibreOffice.

```bash
python buat_anggaran.py   # menimpa kedua file .xlsx
python -m pytest tests
```
