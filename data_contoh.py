"""Data contoh (fiktif) dan kamus kata kunci bawaan."""
import datetime as dt
import random

# (kategori, sifat). Urutan dan jumlah baris per sifat menentukan tata letak sheet Anggaran.
KATEGORI = [
    ("Gaji", "Pemasukan"), ("Pemasukan Lain", "Pemasukan"),
    ("Sewa Rumah", "Tetap"), ("Listrik & Air", "Tetap"), ("Internet & Pulsa", "Tetap"),
    ("Sekolah Anak", "Tetap"), ("Asuransi & BPJS", "Tetap"), (None, "Tetap"),
    ("Belanja Dapur", "Kebutuhan"), ("Transportasi", "Kebutuhan"), ("Kesehatan", "Kebutuhan"),
    ("Keperluan Rumah", "Kebutuhan"), ("Sosial & Sedekah", "Kebutuhan"), (None, "Kebutuhan"),
    ("Makan di Luar", "Keinginan"), ("Kopi & Jajan", "Keinginan"), ("Belanja Online", "Keinginan"),
    ("Langganan Digital", "Keinginan"), ("Hiburan", "Keinginan"), ("Biaya Bank & Admin", "Keinginan"),
    (None, "Keinginan"),
    ("Tak Terduga", "Tak Terduga"), ("Cicilan Utang", "Utang"), ("Tabungan", "Tabungan"),
    ("Transfer Antar Rekening", "Abaikan"),
]

# (kata kunci, nama toko/jasa, kategori, tanda)
KAMUS = [
    ("GAJI", "Gaji", "Gaji", None), ("PAYROLL", "Gaji", "Gaji", None),
    ("BUNGA TABUNGAN", "Bunga tabungan", "Pemasukan Lain", None), ("CASHBACK", "Cashback", "Pemasukan Lain", None),
    ("SEWA RUMAH", "Sewa rumah", "Sewa Rumah", None), ("KONTRAKAN", "Sewa rumah", "Sewa Rumah", None),
    ("PLN", "PLN", "Listrik & Air", None), ("PDAM", "PDAM", "Listrik & Air", None),
    ("INDIHOME", "IndiHome", "Internet & Pulsa", "Bisa nego"), ("BIZNET", "Biznet", "Internet & Pulsa", "Bisa nego"),
    ("FIRST MEDIA", "First Media", "Internet & Pulsa", "Bisa nego"), ("TELKOMSEL", "Telkomsel", "Internet & Pulsa", "Bisa nego"),
    ("XL AXIATA", "XL", "Internet & Pulsa", "Bisa nego"), ("INDOSAT", "Indosat", "Internet & Pulsa", "Bisa nego"),
    ("SPP", "SPP sekolah", "Sekolah Anak", None), ("BPJS", "BPJS Kesehatan", "Asuransi & BPJS", None),
    ("ASURANSI", "Asuransi", "Asuransi & BPJS", None), ("PRUDENTIAL", "Prudential", "Asuransi & BPJS", "Bisa nego"),
    ("INDOMARET", "Indomaret", "Belanja Dapur", None), ("ALFAMART", "Alfamart", "Belanja Dapur", None),
    ("SUPERINDO", "Superindo", "Belanja Dapur", None), ("HYPERMART", "Hypermart", "Belanja Dapur", None),
    ("PASAR", "Pasar", "Belanja Dapur", None), ("SAYURBOX", "Sayurbox", "Belanja Dapur", None),
    ("PERTAMINA", "Pertamina", "Transportasi", None), ("SHELL", "Shell", "Transportasi", None),
    ("GOJEK", "Gojek", "Transportasi", None), ("GRAB", "Grab", "Transportasi", None),
    ("E-TOLL", "E-toll", "Transportasi", None), ("KERETA API", "Kereta api", "Transportasi", None), ("PARKIR", "Parkir", "Transportasi", None),
    ("APOTEK", "Apotek", "Kesehatan", None), ("KLINIK", "Klinik", "Kesehatan", None), ("HALODOC", "Halodoc", "Kesehatan", None),
    ("LAUNDRY", "Laundry", "Keperluan Rumah", None), ("GALON", "Galon & gas", "Keperluan Rumah", None),
    ("MR DIY", "MR DIY", "Keperluan Rumah", None),
    ("SEDEKAH", "Sedekah", "Sosial & Sedekah", None), ("ZAKAT", "Zakat", "Sosial & Sedekah", None),
    ("GOFOOD", "GoFood", "Makan di Luar", None), ("GRABFOOD", "GrabFood", "Makan di Luar", None),
    ("SHOPEEFOOD", "ShopeeFood", "Makan di Luar", None), ("RESTO", "Restoran", "Makan di Luar", None),
    ("KOPI KENANGAN", "Kopi Kenangan", "Kopi & Jajan", None), ("JANJI JIWA", "Janji Jiwa", "Kopi & Jajan", None),
    ("STARBUCKS", "Starbucks", "Kopi & Jajan", None), ("MIXUE", "Mixue", "Kopi & Jajan", None),
    ("TOKOPEDIA", "Tokopedia", "Belanja Online", None), ("SHOPEE", "Shopee", "Belanja Online", None),
    ("LAZADA", "Lazada", "Belanja Online", None), ("TIKTOK SHOP", "TikTok Shop", "Belanja Online", None),
    ("NETFLIX", "Netflix", "Langganan Digital", "Langganan"), ("SPOTIFY", "Spotify", "Langganan Digital", "Langganan"),
    ("YOUTUBE", "YouTube Premium", "Langganan Digital", "Langganan"), ("DISNEY", "Disney+", "Langganan Digital", "Langganan"),
    ("VIDIO", "Vidio", "Langganan Digital", "Langganan"), ("ICLOUD", "iCloud", "Langganan Digital", "Langganan"),
    ("GOOGLE ONE", "Google One", "Langganan Digital", "Langganan"),
    ("CGV", "CGV", "Hiburan", None), ("XXI", "Cinema XXI", "Hiburan", None), ("WISATA", "Wisata", "Hiburan", None),
    ("BIAYA ADM", "Biaya admin bank", "Biaya Bank & Admin", "Biaya"), ("BIAYA TRANSFER", "Biaya transfer", "Biaya Bank & Admin", "Biaya"),
    ("DENDA", "Denda telat", "Biaya Bank & Admin", "Biaya"),
    ("BENGKEL", "Bengkel", "Tak Terduga", None), ("SERVIS", "Servis", "Tak Terduga", None),
    ("KARTU KREDIT", "Kartu kredit", "Cicilan Utang", None), ("CICILAN MOTOR", "Cicilan motor", "Cicilan Utang", None),
    ("PAYLATER", "Paylater", "Cicilan Utang", None), ("KPR", "KPR", "Cicilan Utang", None),
    ("TRF TABUNGAN", "Tabungan", "Tabungan", None), ("REKSA DANA", "Reksa dana", "Tabungan", None),
    ("PINDAH DANA", "Pindah dana", "Transfer Antar Rekening", None), ("TARIK TUNAI", "Tarik tunai", "Keperluan Rumah", None),
]

PEMASUKAN = [("Gaji A", 9_000_000, 25, "A"), ("Gaji B", 6_000_000, 28, "B")]
# nama, jumlah, tanggal, bisa autopay, sudah autopay, milik
TAGIHAN = [
    ("Sewa rumah", 2_200_000, 1, "Tidak", "Tidak", "Bersama"), ("Listrik PLN", 460_000, 20, "Ya", "Tidak", "Bersama"),
    ("Air PDAM", 120_000, 20, "Ya", "Tidak", "Bersama"), ("IndiHome", 415_000, 15, "Ya", "Ya", "Bersama"),
    ("Telkomsel", 150_000, 5, "Ya", "Ya", "A"), ("SPP sekolah", 600_000, 10, "Tidak", "Tidak", "Bersama"),
    ("BPJS Kesehatan", 300_000, 10, "Ya", "Ya", "Bersama"), ("Asuransi", 350_000, 12, "Ya", "Ya", "A"),
    ("Kartu kredit (minimum)", 700_000, 18, "Ya", "Tidak", "A"), ("Cicilan motor", 850_000, 7, "Ya", "Ya", "B"),
    ("Paylater", 300_000, 27, "Tidak", "Tidak", "B"),
]
UTANG = [("Kartu kredit", 14_000_000, 0.21, 700_000), ("Cicilan motor", 9_000_000, 0.18, 850_000),
         ("Paylater", 2_400_000, 0.30, 300_000)]
UTANG_EKSTRA = 400_000
# nama, target (None = rumus dana darurat), terkumpul, tenggat, rekening
TUJUAN = [
    ("Dana darurat", None, 8_000_000, dt.date(2028, 11, 1), "Rekening darurat (bank terpisah)"),
    ("Mudik Lebaran", 3_000_000, 900_000, dt.date(2027, 2, 1), "Kantong Mudik"),
    ("Laptop sekolah", 5_000_000, 500_000, dt.date(2027, 6, 1), "Kantong Sekolah"),
]
PATUNGAN = [(dt.date(2026, 12, 1), "Sewa rumah", 2_200_000, "A"), (dt.date(2026, 12, 5), "Belanja bulanan Superindo", 650_000, "B"),
            (dt.date(2026, 12, 10), "SPP sekolah", 600_000, "B")]
SALDO_AWAL = 12_000_000


def transaksi():
    """Mutasi fiktif Agustus-November 2026: (tanggal, keterangan, keluar, masuk)."""
    r = random.Random(7)
    out = []
    bulat = lambda a, b, k=500: r.randrange(a, b + 1, k)
    for i, bln in enumerate((8, 9, 10, 11)):
        t = lambda d, ket, keluar=None, masuk=None: out.append((dt.date(2026, bln, d), ket, keluar, masuk))
        t(1, "TRSF SEWA RUMAH", 2_200_000)
        t(3, "TARIK TUNAI ATM", 150_000)
        t(4, "SEDEKAH MASJID", 200_000)
        t(5, "TELKOMSEL HALO", 150_000)
        t(7, "AUTODEBET CICILAN MOTOR", 850_000)
        t(10, "SPP SD", 600_000); t(10, "BPJS KESEHATAN", 300_000)
        t(12, "ASURANSI JIWA", 350_000)
        t(15, "INDIHOME", (385_000, 385_000, 415_000, 415_000)[i])
        t(18, "PEMBAYARAN KARTU KREDIT", (700_000, 700_000, 700_000, 1_100_000)[i])
        t(20, "PLN PASCABAYAR", (430_000, 445_000, 460_000, 455_000)[i]); t(20, "PDAM", 120_000)
        t(25, "GAJI PT CONTOH", None, 9_000_000); t(28, "GAJI CV CONTOH", None, 6_000_000)
        t(26, "TRF TABUNGAN", (800_000, 700_000, 500_000, 1_000_000)[i])
        t(27, "PAYLATER", 300_000)
        t(2, "NETFLIX.COM", 120_000); t(6, "SPOTIFY", 54_990); t(9, "YOUTUBE PREMIUM", 59_000); t(11, "VIDIO", 39_000)
        t(28, "BIAYA ADM", 15_000)
        for d in (8, 17, 24): t(d, "BIAYA TRANSFER", 6_500)
        for d in (2, 9, 16, 23): t(d, "SUPERINDO", bulat(330_000, 420_000))
        for d in (5, 12, 19, 26): t(d, r.choice(("INDOMARET", "ALFAMART")), bulat(60_000, 110_000))
        for d in (7, 14, 21, 27): t(d, "PASAR MINGGU", bulat(100_000, 150_000))
        for d in (3, 13, 23): t(d, "PERTAMINA SPBU", bulat(130_000, 180_000))
        for d in (6, 11, 18, 25): t(d, "GOJEK GORIDE", bulat(18_000, 35_000))
        t(16, "E-TOLL TOPUP", 200_000); t(14, "GALON DAN GAS", 95_000); t(19, "APOTEK", bulat(60_000, 150_000))
        for d in (4, 11, 18, 22, 26, 28)[: 3 + i]: t(d, "GOFOOD", bulat(75_000, 125_000))
        t(20, "GRABFOOD", bulat(80_000, 120_000)); t(15, "RESTO KELUARGA", bulat(230_000, 300_000))
        for d in range(1, 28, 3): t(d, "KOPI KENANGAN", bulat(22_000, 38_000))
        for d in (5, 17, 26): t(d, "MIXUE", bulat(16_000, 30_000))
        t(8, "SHOPEE", bulat(150_000, 280_000)); t(21, "TOKOPEDIA", bulat(180_000, 350_000))
        t(22, "CGV", (150_000, 100_000, 200_000, 150_000)[i])
        if i == 1: t(12, "BENGKEL MOTOR", 350_000)
        if i == 3: t(9, "SERVIS KULKAS", 475_000); t(24, "PINDAH DANA KE REK SENDIRI", 500_000)
    return sorted(out, key=lambda x: (x[0], x[1]))
