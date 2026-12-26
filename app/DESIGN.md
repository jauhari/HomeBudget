# Desain: kalender dinding

Rumah tangga Indonesia sudah punya dasbor keuangan: kalender dinding. Tanggal gajian dan jatuh tempo
dilingkari pulpen, lalu dicoret kalau sudah beres. Aplikasi ini meneruskan kebiasaan itu.

**Pembaca:** orang yang mencatat belanja sambil berdiri di kasir, dan pasangannya yang bertanya "masih aman?".
**Tugas utama layar pertama:** menjawab berapa yang aman dibelanjakan hari ini, lalu memperlihatkan bulannya.

## Warna

| Nama | Terang | Gelap | Dipakai untuk |
|---|---|---|---|
| Tembok telur asin | `#bcd8d1` | `#0e1a1b` | latar |
| Kertas | `#ffffff` | `#182527` | lembar isi |
| Tinta | `#17233b` | `#eaf0ef` | angka dan teks |
| Pulpen | `#1f49d6` | `#93a9ff` | semua yang ditulis atau bisa ditekan pengguna |
| Tanggal merah | `#c4202e` | `#ff8a90` | hari Minggu dan angka yang lewat batas |
| Stabilo | `#ffe45c` | `#e6cb3f` | hari ini, satu tempat saja per layar |

"Aman" tidak diberi warna. Hanya masalah yang berwarna, supaya yang merah benar-benar terbaca.

## Huruf

Satu keluarga, Archivo variabel (berat dan lebar). Angka kalender dan judul bulan: berat 800, lebar 75%, seperti
cetakan kalender toko. Teks: berat 400-600, lebar 100%. Angka uang selalu `tabular-nums`.

## Tata letak

Lembar kertas rata kiri di atas tembok, bukan kisi kartu. Satu layar satu lembar utama; pemisah memakai garis tipis.
Navigasi berupa kata, tanpa ikon; tab aktif digaris bawah pulpen. Mulai 960 px, kalender di kiri dan rincian di kanan.

## Gerak

Hanya menjawab tindakan, hanya `transform`, `opacity`, dan goresan SVG, paling lama 380 ms:

- ganti bulan: lembar dibalik ke atas dari jilidnya;
- tagihan lunas: lingkarannya dicoret pulpen;
- catatan tersimpan: tanggalnya disapu stabilo, angka jatah bergulir ke nilai baru;
- lembar bawah bisa ditarik untuk ditutup.

Tidak ada animasi masuk saat layar dibuka. `prefers-reduced-motion` mematikan semuanya.

## Yang sengaja tidak dipakai

Kisi kartu membulat dengan bayangan sama, label huruf besar berjarak, emoji sebagai ikon kategori, gradien,
grafik donat, kata penyemangat. Pesan galat menyebut apa yang terjadi dan cara membereskannya.
