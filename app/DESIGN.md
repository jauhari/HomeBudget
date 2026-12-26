# Desain: kalender dinding

Rumah tangga Indonesia sudah punya dasbor keuangan: kalender dinding. Tanggal gajian dan jatuh tempo
dilingkari pulpen, lalu dicoret kalau sudah beres. Aplikasi ini meneruskan kebiasaan itu.

**Pembaca:** orang yang mencatat belanja sambil berdiri di kasir, dan pasangannya yang bertanya "masih aman?".
**Tugas utama layar pertama:** menjawab berapa yang aman dibelanjakan hari ini, lalu memperlihatkan bulannya.

## Warna

Kalender toko dicetak dua warna: satu warna utama dan merah untuk hari Minggu. Aplikasi ini memakai aturan yang sama.
Warna utamanya hijau UsahaMu (`#0b6e4a`), supaya kedua aplikasi terasa satu keluarga.

| Nama | Terang | Gelap | Dipakai untuk |
|---|---|---|---|
| Papan | `#0b3f2e` | `#0a2f22` | bidang atas setiap layar dan halaman awal |
| Hijau | `#0b6e4a` | `#74d1a4`, bidang `#0f7d55` | semua yang ditulis, ditekan, atau dipilih; hari ini; uang masuk |
| Kertas | `#ffffff` | `#16211c` | lembar isi |
| Latar | `#eff4f0` | `#0d1512` | jeda antar lembar; hijau yang sangat encer |
| Tinta | `#15211b` | `#e8efea` | angka dan teks |
| Merah | `#b3261e` | `#ff9c92` | hari Minggu dan angka yang lewat batas, tidak ada yang lain |

Tidak ada warna ketiga. Grafik memakai hijau untuk yang dibahas dan abu-abu untuk pembandingnya; pasangan itu diperiksa untuk
buta warna, dan selalu ada legenda serta tabel. Di atas papan, token yang sama dibalik lewat kelas `.board`.

## Huruf

Satu keluarga, Archivo variabel (berat dan lebar). Angka kalender dan judul bulan: berat 800, lebar 75%, seperti
cetakan kalender toko. Teks: berat 400-600, lebar 100%. Angka uang selalu `tabular-nums`.

## Tata letak

Papan hijau di atas memuat jawaban layar itu, lalu lembar kertas rata kiri di bawahnya, bukan kisi kartu. Pemisah memakai
garis tipis. Navigasi berupa kata, tanpa ikon; tab aktif digaris bawah. Mulai 960 px, kalender di kiri dan rincian di kanan,
bertumpu pada tepi papan.

Halaman awal memperlihatkan produknya langsung: lembar bulan ini tergantung dari tepi atas layar. Sesudahnya satu pertanyaan
per layar, dimulai dari cara uang masuk, karena itu yang menentukan semua hitungan.

## Gerak

Hanya menjawab tindakan, hanya `transform`, `opacity`, dan goresan SVG, paling lama 380 ms:

- ganti bulan: lembar dibalik ke atas dari jilidnya;
- tagihan lunas: lingkarannya dicoret pulpen;
- catatan tersimpan: tanggalnya disapu hijau, angka jatah bergulir ke nilai baru;
- lembar bawah bisa ditarik untuk ditutup.

Satu-satunya animasi tanpa disentuh: lingkaran di lembar halaman awal digoreskan sekali saat dibuka. `prefers-reduced-motion` mematikan semuanya.

## Yang sengaja tidak dipakai

Kisi kartu membulat dengan bayangan sama, label huruf besar berjarak, emoji sebagai ikon kategori, gradien,
grafik donat, kata penyemangat. Pesan galat menyebut apa yang terjadi dan cara membereskannya.
