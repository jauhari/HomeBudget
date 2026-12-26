"""Membuat workbook anggaran rumah tangga (versi contoh dan versi kosong).

    python buat_anggaran.py            -> kedua file di folder ini
    python buat_anggaran.py folder/    -> kedua file di folder lain
"""
import datetime as dt
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import CharacterProperties, Font as DFont, Paragraph, ParagraphProperties
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.hyperlink import Hyperlink

import data_contoh as D

# Format akuntansi: angka rata kanan, minus dalam kurung, nol jadi strip. RPS memakai lambang Rp di tepi kiri sel
# (untuk ringkasan dan total); RP tanpa lambang (untuk isi tabel).
RP = '_(* #,##0_);_(* (#,##0);_(* "-"_);_(@_)'
RPS = '_("Rp"* #,##0_);_("Rp"* (#,##0);_("Rp"* "-"_);_(@_)'
RPK = '"Rp"#,##0;("Rp"#,##0);"-"'  # angka besar di kartu Dasbor
PCT = '0.0%_);(0.0%);"-"_)'
TGL, BLN, INT = "dd/mm/yyyy", "[$-421]mmm yyyy", '0_);(0);"-"_)'
NAVY, BIRU, TINTA, REDUP = "16324F", "257DE0", "1F2937", "5B6675"
KEPALA, ABU, KREM, GARIS_WARNA = "E8EDF3", "F4F6F9", "FFFAE6", "E3E8EE"
EMAS, HELPER = "C99A2E", "9AA5B1"
sisi = lambda gaya, warna=NAVY: Side(style=gaya, color=warna)
GARIS = Border(bottom=sisi("thin", GARIS_WARNA))
GARIS_TOTAL = Border(top=sisi("thin"), bottom=sisi("double"))
GARIS_SUBTOTAL = Border(top=sisi("thin"), bottom=sisi("thin", GARIS_WARNA))
ISI = lambda c: PatternFill("solid", fgColor=c)

TX1, TX2 = 6, 2005        # baris Transaksi
KM1, KM2 = 5, 154         # baris Kamus
KT1 = 15                  # baris kategori pertama di Anggaran
KT2 = KT1 + len(D.KATEGORI) - 1
HB1, HB2 = 5, 4 + len(D.KATEGORI)  # baris Hitung_Bulanan
BULAN_JADWAL = 240        # 20 tahun
N_UTANG = 6

TX = {k: f"Transaksi!${c}${TX1}:${c}${TX2}" for k, c in
      dict(tgl="A", ket="B", keluar="C", masuk="D", manual="E", kat="F", bln="G", toko="H").items()}
KAT = f"Anggaran!$A${KT1}:$A${KT2}"
SIFAT = f"Anggaran!$B${KT1}:$B${KT2}"
BATAS = f"Anggaran!$I${KT1}:$I${KT2}"
NAIK = '"Naik"'
NAMA_PENUH = '"Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"'
NAMA_BLN = '"Jan","Feb","Mar","Apr","Mei","Jun","Jul","Agu","Sep","Okt","Nov","Des"'


KONSUMSI = ("Tetap", "Kebutuhan", "Keinginan", "Tak Terduga")


def rp(x):
    """Rupiah di dalam teks. FIXED mengikuti pemisah ribuan komputer pengguna."""
    return f'"Rp"&FIXED({x},0,FALSE)'


def bln(x):
    return f'CHOOSE(MONTH({x}),{NAMA_BLN})&" "&YEAR({x})'


def batas_sifat(*sifat):
    return "(" + "+".join(f'SUMIFS({BATAS},{SIFAT},"{s}")' for s in sifat) + ")"


def pilih_sifat(sifat):
    return "(" + "+".join(f'({SIFAT}="{s}")' for s in sifat) + ")"


def huruf(size=10, warna=TINTA, **k):
    return Font(name="Arial", size=size, color=warna, **k)


class Lembar:
    """Pembungkus tipis supaya gaya sel konsisten."""
    semua = []

    def __init__(self, wb, nama, judul, sub, lebar, warna=NAVY, satu_halaman=False):
        self.ws = ws = wb.create_sheet(nama)
        self.kepala_ada, self.lebar = [], len(lebar)
        Lembar.semua.append(self)
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.tabColor = warna
        if warna == HELPER:
            ws.sheet_state = "hidden"
        for i, w in enumerate(lebar, 1):
            ws.column_dimensions[L(i)].width = w
            for r in (1, 2):
                ws.cell(r, i).fill = ISI(NAVY)
        ws["A1"], ws["A2"] = judul, sub
        ws["A1"].font, ws["A2"].font = huruf(16, "FFFFFF", bold=True), huruf(9, "C9D5E3")
        ws["A1"].alignment = Alignment(horizontal="left", vertical="bottom", indent=1)
        ws["A2"].alignment = Alignment(horizontal="left", vertical="top", indent=1)
        ws.row_dimensions[1].height, ws.row_dimensions[2].height = 32, 20
        ws.page_setup.orientation, ws.page_setup.paperSize = "landscape", 9
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, int(satu_halaman)
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_margins.left = ws.page_margins.right = 0.4
        ws.oddFooter.left.text, ws.oddFooter.right.text = "&A", "Halaman &P dari &N"

    def isi(self, ref, v, fmt=None, input=False, tebal=False, wrap=False, rata=None):
        c = self.ws[ref]
        c.value = v
        if input:
            c.fill = ISI(KREM)
        c.font = huruf(warna="0000FF" if input else TINTA, bold=tebal)
        c.border = GARIS
        if fmt:
            c.number_format = fmt
        rata = rata or (None if fmt else "left")
        c.alignment = Alignment(wrap_text=wrap, vertical="center", horizontal=rata, indent=int(rata == "left"))
        return c

    def kepala(self, baris, judul, kol=1):
        for i, j in enumerate(judul, kol):
            c = self.ws.cell(baris, i, j)
            c.font, c.fill = huruf(9, NAVY, bold=True), ISI(KEPALA)
            c.border = Border(top=sisi("thin"), bottom=sisi("medium"))
        self.kepala_ada.append((baris, kol, len(judul)))
        self.ws.row_dimensions[baris].height = 32

    def bagian(self, baris, teks):
        c = self.ws.cell(baris, 1, teks)
        c.font, c.alignment = huruf(12, NAVY, bold=True), Alignment(horizontal="left", vertical="center", indent=1)
        self.ws.row_dimensions[baris].height = 24

    def kartu(self, baris, label, v, fmt=None, cat=None, input=False, tebal=False, total=False):
        self.isi(f"A{baris}", label, tebal=total)
        self.isi(f"B{baris}", v, RPS if fmt == RP else fmt, input=input, tebal=tebal or total, rata=None if fmt == RP else "right")
        if total:
            self.garis_total(baris, 2)
        if cat:
            self.catatan(f"C{baris}", cat)

    def catatan(self, ref, teks):
        self.ws[ref] = teks
        self.ws[ref].font = huruf(9, REDUP)
        self.ws[ref].alignment = Alignment(vertical="center", horizontal="left", indent=1)

    def garis_total(self, baris, sampai, gaya=GARIS_TOTAL, dari=1):
        for i in range(dari, sampai + 1):
            c = self.ws.cell(baris, i)
            c.border, c.fill = gaya, ISI(ABU)

    def total(self, baris, kolom, r1, r2, fmt=RPS, label="TOTAL", sampai=None):
        sampai = sampai or max(kolom)
        for i in range(1, sampai + 1):
            k = L(i)
            v = label if i == 1 else f"=SUM({k}{r1}:{k}{r2})" if i in kolom else None
            self.isi(f"{k}{baris}", v, fmt if i in kolom else None, tebal=True)
        self.garis_total(baris, sampai)

    def selesai(self):
        """Ratakan judul kolom mengikuti isinya, samakan tinggi baris, dan siapkan cetak."""
        ws = self.ws
        for b, k, n in self.kepala_ada:
            for i in range(k, k + n):
                bawah = next((c for c in (ws.cell(b + 1, i), ws.cell(b + 2, i)) if c.number_format != "General"), ws.cell(b + 1, i))
                angka = bawah.number_format != "General" and bawah.alignment.horizontal != "left"
                ws.cell(b, i).alignment = Alignment(wrap_text=True, vertical="center", horizontal="right" if angka else "left", indent=0 if angka else 1)
        for r in range(3, ws.max_row + 1):
            if ws.row_dimensions[r].height is None:
                ws.row_dimensions[r].height = 19 if r > 3 else 10 if ws["A3"].value is None else 19

    def pilihan(self, sel, sumber):
        dv = DataValidation(type="list", formula1=sumber if "!" in sumber else f'"{sumber}"', allow_blank=True)
        self.ws.add_data_validation(dv)
        dv.add(sel)

    def warnai(self, sel, rumus, bg, fg):
        self.ws.conditional_formatting.add(sel, FormulaRule(formula=[rumus], fill=ISI(bg) if bg else None, font=Font(color=fg)))

    def kuning(self, sel, rumus): self.warnai(sel, rumus, "FEF3DC", "8A5300")

    def pudar(self, sel, rumus):
        """Sembunyikan strip di baris cadangan yang belum dipakai."""
        self.warnai(sel, rumus, None, "FFFFFF")

    def merah(self, sel, rumus): self.warnai(sel, rumus, "FDECEA", "9C1C12")
    def hijau(self, sel, rumus): self.warnai(sel, rumus, "E7F4EA", "1D6B32")


# ---------------------------------------------------------------- Pengaturan
def pengaturan(wb, contoh):
    s = Lembar(wb, "Pengaturan", "Pengaturan", "Semua asumsi ada di sini. Ubah sel krem; sheet lain ikut berubah.", [44, 18, 100], EMAS)
    s.kepala(4, ["Asumsi", "Nilai", "Penjelasan"])
    P, baris = {}, 5

    def tambah(kunci, label, v, fmt, cat, input=True):
        nonlocal baris
        s.kartu(baris, label, v, fmt, cat, input=input)
        s.ws[f"C{baris}"].border = GARIS
        P[kunci] = f"Pengaturan!$B${baris}"
        baris += 1

    ada = lambda b: f"(COUNTIFS({TX['bln']},{b})>0)"
    tambah("dasar", "Bulan dasar pertama", dt.date(2026, 8, 1), BLN, "Tanggal 1 dari bulan pertama mutasi Anda. Rata-rata dan saran batas dihitung dari 3 bulan mulai di sini.")
    tambah("cek", "Bulan yang dicek", dt.date(2026, 11, 1), BLN, "Tanggal 1 dari bulan yang mau dievaluasi di CekBulanan. Majukan sebulan setelah bulan itu selesai.")
    d, c = P["dasar"].split("!")[1], P["cek"].split("!")[1]
    tambah("rencana", "Bulan yang direncanakan", f"=EDATE({c},1)", BLN, "Otomatis: sebulan setelah bulan yang dicek. Dipakai Tagihan, Tabungan, dan Utang.", False)
    tambah("bocor", "Bulan terakhir untuk Kebocoran", f"=IF({ada(c)},{c},EDATE({d},2))", BLN, "Otomatis: bulan yang dicek, atau bulan dasar ke-3 kalau bulan yang dicek belum ada datanya.", False)
    b = P["bocor"].split("!")[1]
    tambah("n_dasar", "Jumlah bulan dasar yang ada datanya", f"=MAX(1,{ada(d)}+{ada(f'EDATE({d},1)')}+{ada(f'EDATE({d},2)')})", INT, "Pembagi rata-rata, supaya data kurang dari 3 bulan tetap dihitung benar.", False)
    tambah("n_bocor", "Jumlah bulan di jendela Kebocoran", f"=MAX(1,{ada(b)}+{ada(f'EDATE({b},-1)')}+{ada(f'EDATE({b},-2)')})", INT, "Pembagi untuk biaya per tahun di Kebocoran.", False)
    tambah("a", "Nama orang A", "Orang A", None, "Dipakai di Bersama.")
    tambah("b", "Nama orang B", "Orang B", None, "Dipakai di Bersama. Kalau sendiri, abaikan sheet Bersama.")
    tambah("hemat_butuh", "Potongan untuk Kebutuhan", 0.05, PCT, "Asumsi: batas Kebutuhan = rata-rata dikurangi persentase ini.")
    tambah("hemat_ingin", "Potongan untuk Keinginan", 0.20, PCT, "Asumsi: batas Keinginan = rata-rata dikurangi persentase ini.")
    tambah("tak_terduga", "Cadangan Tak Terduga (% pemasukan)", 0.02, PCT, "Asumsi: batas Tak Terduga minimal sebesar ini.")
    tambah("target_tab", "Target tabungan (% pemasukan)", 0.10, PCT, "Asumsi awal. Naikkan setelah utang berbunga tinggi lunas.")
    tambah("bebas", "Uang bebas dari sisa", 0.10, PCT, "Bagian sisa bulanan yang sengaja tidak ditabung supaya tidak terasa tersiksa.")
    tambah("darurat", "Dana darurat (bulan)", 3, INT, "Kali biaya Tetap + Kebutuhan + cicilan minimum. Umumnya 3-6 bulan.")
    tambah("kecil", "Belanja kecil: maksimal per transaksi", 50_000, RP, "Rata-rata di bawah angka ini dan sering = kebocoran 'Kecil tapi sering'.")
    tambah("sering", "Belanja kecil: minimal kali per bulan", 4, INT, "Batas bawah untuk disebut sering.")
    tambah("naik", "Kenaikan yang dianggap bocor", 0.05, PCT, "Bulan terakhir dibanding rata-rata dua bulan sebelumnya. Kategorinya juga harus naik.")
    tambah("naik_rp", "Kenaikan minimal (Rp per bulan)", 25_000, RP, "Kenaikan di bawah angka ini diabaikan.")
    tambah("batasi", "Penghematan bila dibatasi", 0.50, PCT, "Asumsi: kebocoran yang dibatasi berkurang sebesar ini.")
    tambah("buffer", "Cadangan rekening (% tagihan)", 0.10, PCT, "Ditambahkan di atas titik saldo terendah di Tagihan.")
    tambah("jarak", "Tagihan terlalu jauh dari gajian (hari)", 10, INT, "Lewat dari ini, Tagihan menyarankan geser tanggal.")
    tambah("toleransi", "Toleransi lewat batas", 0.05, PCT, "Lewat sampai sekian persen dari batas belum disebut jebol di CekBulanan.")
    s.ws.freeze_panes = "A5"
    if contoh:
        s.ws[P["a"].split("!")[1].replace("$", "")] = "Andi"
        s.ws[P["b"].split("!")[1].replace("$", "")] = "Budi"
    return P


# ---------------------------------------------------------------- Transaksi + Kamus
def transaksi(wb, contoh):
    s = Lembar(wb, "Transaksi", "Transaksi", "Tempel mutasi rekening di kolom krem A-D. Kategori terisi otomatis dari Kamus; kolom Koreksi hanya untuk membetulkan.",
               [13, 40, 16, 16, 24, 26, 13, 24, 9], EMAS)
    s.catatan("A3", "Jumlah diisi angka saja, tanpa 'Rp'. Tanggal yang tidak terbaca berubah merah. Jangan tempel nomor rekening atau nomor kartu.")
    for a, z, teks, latar in (("A", "E", "ANDA ISI", KREM), ("F", "H", "TERISI OTOMATIS", ABU)):
        for k in range(ord(a), ord(z) + 1):
            s.ws[f"{chr(k)}4"].fill = ISI(latar)
        s.ws[f"{a}4"], s.ws[f"{a}4"].font = teks, huruf(8, REDUP, bold=True)
        s.ws[f"{a}4"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    s.kepala(5, ["Tanggal", "Keterangan", "Keluar", "Masuk", "Koreksi kategori", "Kategori", "Bulan", "Toko/jasa", "Baris Kamus"])
    kata, awal = f"Kamus!$A${KM1}:$A${KM2}", KM1 - 1
    data = D.transaksi() if contoh else []
    for r in range(TX1, TX2 + 1):
        t = data[r - TX1] if r - TX1 < len(data) else (None,) * 4
        for k, v, f in zip("ABCDE", (*t, None), (TGL, None, RP, RP, None)):
            s.isi(f"{k}{r}", v, f, input=True, rata="left" if k == "A" else None)
        # Kata kunci terpanjang menang (GOFOOD mengalahkan GO); seri dimenangkan baris teratas.
        s.isi(f"I{r}", f'=IF(B{r}="",0,MOD(1000-MOD(SUMPRODUCT(MAX(({kata}<>"")*ISNUMBER(SEARCH({kata},B{r}))*(LEN({kata})*1000+1000-(ROW({kata})-{awal})))),1000),1000))', INT)
        s.isi(f"F{r}", f'=IF(B{r}="","",IF(E{r}<>"",E{r},IF(I{r}=0,"Belum dikategorikan",INDEX(Kamus!$C${KM1}:$C${KM2},I{r}))))')
        s.isi(f"G{r}", f'=IF(ISNUMBER(A{r}),DATE(YEAR(A{r}),MONTH(A{r}),1),"")', BLN, rata="left")
        s.isi(f"H{r}", f'=IF(OR(B{r}="",I{r}=0),"",INDEX(Kamus!$B${KM1}:$B${KM2},I{r}))')
    s.pilihan(f"E{TX1}:E{TX2}", KAT)
    s.merah(f"F{TX1}:F{TX2}", f'$F{TX1}="Belum dikategorikan"')
    s.merah(f"A{TX1}:A{TX2}", f'AND($A{TX1}<>"",NOT(ISNUMBER($A{TX1})))')
    s.ws.freeze_panes, s.ws.print_title_rows = f"A{TX1}", "1:5"
    s.ws.column_dimensions["I"].outlineLevel, s.ws.column_dimensions["I"].hidden = 1, True  # nomor baris Kamus, hanya untuk rumus
    s.ws.auto_filter.ref = f"A5:I{TX2}"


def kamus(wb):
    s = Lembar(wb, "Kamus", "Kamus kata kunci", "Kalau Keterangan mengandung kata kunci ini, kategorinya terisi sendiri. Kata kunci terpanjang menang. Tambah baris di bawah.",
               [28, 28, 28, 18], EMAS)
    s.kepala(4, ["Kata kunci", "Toko/jasa", "Kategori", "Tanda"])
    for r in range(KM1, KM2 + 1):
        k = D.KAMUS[r - KM1] if r - KM1 < len(D.KAMUS) else (None,) * 4
        for kol, v in zip("ABCD", k):
            s.isi(f"{kol}{r}", v, input=True)
    s.pilihan(f"C{KM1}:C{KM2}", KAT)
    s.pilihan(f"D{KM1}:D{KM2}", "Langganan,Biaya,Bisa nego")
    s.ws.freeze_panes = "A5"


# ---------------------------------------------------------------- 1. Anggaran
def neto(kat, bulan, sifat):
    k = f"SUMIFS({TX['keluar']},{TX['kat']},{kat},{TX['bln']},{bulan})"
    m = f"SUMIFS({TX['masuk']},{TX['kat']},{kat},{TX['bln']},{bulan})"
    return f"{m}-{k}" if sifat == "Pemasukan" else f"{k}-{m}"


def anggaran(wb, P):
    s = Lembar(wb, "Anggaran", "1. Anggaran bulanan", "Pemasukan, batas per kategori, target tabungan, dan urutan pelunasan utang.",
               [30, 18, 15, 15, 15, 15, 15, 15, 16, 12, 50], satu_halaman=True)
    luar = batas_sifat("Tetap", "Kebutuhan", "Keinginan", "Tak Terduga")
    s.kartu(4, "Pemasukan rencana", f"={batas_sifat('Pemasukan')}", RP, "Rata-rata bulan dasar, kecuali Anda isi sendiri di kolom H.")
    s.kartu(5, "Batas pengeluaran", f"={luar}", RP, "Tetap + Kebutuhan + Keinginan + Tak Terduga.")
    s.kartu(6, "Cicilan utang", f"={batas_sifat('Utang')}", RP, "Semua cicilan minimum + bayar ekstra, dari sheet Utang.")
    s.kartu(7, "Tabungan", f"={batas_sifat('Tabungan')}", RP, "Dari sheet Tabungan.")
    s.kartu(8, "Sisa belum dialokasikan", "=B4-B5-B6-B7", RP, "Uang bebas. Kalau minus, turunkan batas Keinginan dulu.", total=True)
    s.kartu(9, "Target tabungan", f"=ROUNDUP(B4*{P['target_tab']},-4)", RP)
    s.isi("C9", '=IF(B4=0,"Isi Transaksi dulu",IF(B7>=B9,"Rencana tabungan sudah mencapai target","Kurang "&' + rp("B9-B7") + '&" dari target"))')
    s.kartu(10, "Urutan pelunasan utang", None)
    s.isi("B10", "=Utang!$B$7", tebal=True)
    s.merah("B8", "$B$8<0")
    s.bagian(12, "Rencana per kategori")
    s.catatan("A13", "Nama kategori boleh diganti (samakan juga di Kamus). Kolom H menimpa saran.")
    d = P["dasar"]
    s.kepala(14, ["Kategori", "Sifat", None, None, None, "Rata-rata", "Saran batas", "Batas versi saya", "Batas dipakai", "% dari pemasukan", "Cara menghitung saran"])
    for i, k in enumerate("CDE"):
        c = s.ws[f"{k}14"]
        c.value, c.number_format = f"=EDATE({d},{i})", BLN
    cara = {
        "Pemasukan": ("F{r}", "Rata-rata bulan dasar"),
        "Tetap": ("ROUNDUP(F{r},-4)", "Rata-rata, dibulatkan naik ke 10 ribu"),
        "Kebutuhan": (f"ROUNDUP(F{{r}}*(1-{P['hemat_butuh']}),-4)", "Rata-rata dikurangi potongan Kebutuhan"),
        "Keinginan": (f"ROUNDUP(F{{r}}*(1-{P['hemat_ingin']}),-4)", "Rata-rata dikurangi potongan Keinginan"),
        "Tak Terduga": (f"ROUNDUP(MAX(F{{r}},$B$4*{P['tak_terduga']}),-4)", "Rata-rata atau cadangan minimal, mana yang lebih besar"),
        "Utang": ("IF(Utang!$B$5>0,Utang!$B$5,F{r})", "Cicilan minimum + ekstra dari sheet Utang"),
        "Tabungan": ("Tabungan!$I$20", "Hasil pembagian di sheet Tabungan"),
        "Abaikan": ("0", "Tidak dihitung sebagai pengeluaran"),
    }
    for r, (nama, sifat) in enumerate(D.KATEGORI, KT1):
        s.isi(f"A{r}", nama, input=True)
        s.isi(f"B{r}", sifat)
        for k in "CDE":
            s.isi(f"{k}{r}", f'=IF($A{r}="",0,{neto(f"$A{r}", f"{k}$14", sifat)})', RP)
        s.isi(f"F{r}", f"=SUM(C{r}:E{r})/{P['n_dasar']}", RP)
        rumus, ket = cara[sifat]
        s.isi(f"G{r}", f'=IF($A{r}="",0,{rumus.format(r=r)})', RP)
        s.isi(f"H{r}", None, RP, input=True)
        s.isi(f"I{r}", f'=IF(H{r}="",G{r},H{r})', RP, tebal=True)
        s.isi(f"J{r}", f'=IF(OR($B$4=0,B{r}="Pemasukan"),0,I{r}/$B$4)', PCT)
        s.catatan(f"K{r}", ket)
        s.ws[f"K{r}"].border = GARIS
    s.ws.freeze_panes = "A3"


# ---------------------------------------------------------------- 2. Kebocoran
def kebocoran(wb, P):
    h = Lembar(wb, "Hitung_Bocor", "Perhitungan Kebocoran", "Otomatis, jangan diubah. Satu baris per toko/jasa di Kamus.",
               [24, 24, 14, 14, 14, 14, 14, 10, 14, 20, 16, 16, 16, 12, 16], HELPER)
    h.kepala(4, ["Toko/jasa", "Kategori", "Tanda", "Sifat", "Bulan 1", "Bulan 2", "Bulan 3", "Kali", "Rata-rata/transaksi", "Jenis", "Biaya per tahun", "Kunci urut", "Kunci nego", "Naik?", "Kenaikan per bulan"])
    m = [f"EDATE({P['bocor']},{i})" for i in (-2, -1, 0)]
    for r in range(KM1, KM2 + 1):
        h.isi(f"A{r}", f'=IF(Kamus!B{r}="","",IF(COUNTIF(Kamus!B${KM1}:B{r},Kamus!B{r})=1,Kamus!B{r},""))')
        h.isi(f"B{r}", f'=IF(A{r}="","",Kamus!C{r})')
        h.isi(f"C{r}", f'=IF(OR(A{r}="",Kamus!D{r}=""),"",Kamus!D{r})')
        h.isi(f"D{r}", f'=IF(A{r}="","",IFERROR(INDEX({SIFAT},MATCH(B{r},{KAT},0)),""))')
        for k, b in zip("EFG", m):
            f = lambda arah: f"SUMIFS({TX[arah]},{TX['toko']},$A{r},{TX['bln']},{b})"
            h.isi(f"{k}{r}", f'=IF($A{r}="",0,{f("keluar")}-{f("masuk")})', RP)
        h.isi(f"H{r}", f'=IF(A{r}="",0,COUNTIFS({TX["toko"]},A{r},{TX["keluar"]},">0",{TX["bln"]},">="&{m[0]},{TX["bln"]},"<="&{m[2]}))', INT)
        h.isi(f"I{r}", f"=IF(H{r}>0,SUM(E{r}:G{r})/H{r},0)", RP)
        # Kenaikan toko dibatasi kenaikan kategorinya: pindah dari Indomaret ke Alfamart bukan kebocoran.
        kat = lambda b: f"SUMIFS({TX['keluar']},{TX['kat']},B{r},{TX['bln']},{b})-SUMIFS({TX['masuk']},{TX['kat']},B{r},{TX['bln']},{b})"
        h.isi(f"O{r}", f'=IF(AND(OR(D{r}="Tetap",D{r}="Kebutuhan",D{r}="Keinginan"),MIN(E{r}:F{r})>0),MAX(0,MIN(G{r}-AVERAGE(E{r}:F{r}),({kat(m[2])})-(({kat(m[0])})+({kat(m[1])}))/2)),0)', RP)
        h.isi(f"N{r}", f"=IF(O{r}>=MAX(1,{P['naik_rp']}),IF(O{r}/AVERAGE(E{r}:F{r})>={P['naik']},O{r}/AVERAGE(E{r}:F{r}),0),0)", PCT)
        h.isi(f"J{r}", f'=IF(OR(A{r}="",G{r}<=0),"",IF(C{r}="Biaya","Biaya",IF(OR(C{r}="Langganan",AND(D{r}="Keinginan",MIN(E{r}:G{r})>0,H{r}=3,MAX(E{r}:G{r})-MIN(E{r}:G{r})<=0.05*MAX(E{r}:G{r}))),"Langganan",'
                        f'IF(AND(D{r}="Keinginan",I{r}<={P["kecil"]},H{r}>={P["n_bocor"]}*{P["sering"]}),"Kecil tapi sering",IF(N{r}>0,"Naik","")))))')
        h.isi(f"K{r}", f'=IF(J{r}="",0,IF(J{r}="Naik",O{r}*12,SUM(E{r}:G{r})/{P["n_bocor"]}*12))', RP)
        h.isi(f"L{r}", f"=IF(K{r}>0,K{r}+(1000-ROW())/1000000,0)", RP)
        h.isi(f"M{r}", f'=IF(AND(C{r}="Bisa nego",G{r}>0),G{r}+(1000-ROW())/1000000,0)', RP)
    h.ws.freeze_panes = "B5"

    s = Lembar(wb, "Kebocoran", "2. Pencari kebocoran", "Sepuluh kebocoran terbesar dalam 3 bulan terakhir, biaya setahunnya, dan apa yang dilakukan.",
               [7, 24, 20, 22, 17, 14, 14, 12, 17, 18, 36, 18], satu_halaman=True)
    for r, teks, f in ((4, "Total biaya kebocoran per tahun", "=SUM(I11:I20)"), (5, "Potensi hemat per tahun", "=SUM(L11:L20)"),
                       (6, "dari yang dipotong hari ini", '=SUMIFS(L11:L20,J11:J20,"Potong hari ini")'), (7, "dari yang dibatasi", '=SUMIFS(L11:L20,J11:J20,"Batasi")')):
        for k in "ABCD":
            s.isi(f"{k}{r}", teks if k == "A" else None, tebal=r < 6)
        s.ws[f"A{r}"].alignment = Alignment(horizontal="left", vertical="center", indent=1 if r < 6 else 3)
        s.isi(f"E{r}", f, RPS, tebal=r < 6)
    s.catatan("A8", "Hanya toko/jasa yang ada di Kamus yang terbaca. 'Naik' menghitung kenaikannya saja, bukan seluruh belanjanya.")
    s.kepala(10, ["No", "Toko/jasa", "Jenis", "Kategori", None, None, None, "Kenaikan", "Biaya per tahun", "Tindakan", "Batas baru", "Potensi hemat/tahun"])
    for k, b in zip("EFG", m):
        s.ws[f"{k}10"].value, s.ws[f"{k}10"].number_format = "=" + b, BLN
    hb = lambda k: f"Hitung_Bocor!${k}${KM1}:${k}${KM2}"
    for i, r in enumerate(range(11, 21), 1):
        ada = f"LARGE({hb('L')},$A{r})>0"
        ambil = lambda k, kosong: f"=IF({ada},INDEX({hb(k)},MATCH(LARGE({hb('L')},$A{r}),{hb('L')},0)),{kosong})"
        s.isi(f"A{r}", i, "0", rata="left")
        for k, src in zip("BCD", "AJB"):
            s.isi(f"{k}{r}", ambil(src, '""'))
        for k, src, f in (("E", "E", RP), ("F", "F", RP), ("G", "G", RP), ("H", "N", PCT), ("I", "K", RP)):
            s.isi(f"{k}{r}", ambil(src, "0"), f)
        s.isi(f"J{r}", f'=IF(C{r}="","",IF(OR(C{r}="Biaya",C{r}="Langganan"),"Potong hari ini","Batasi"))')
        s.isi(f"L{r}", f'=IF(J{r}="",0,IF(J{r}="Batasi",I{r}*{P["batasi"]},I{r}))', RP)
        s.isi(f"K{r}", f'=IF(J{r}="","",IF(J{r}="Batasi","Maksimal "&{rp(f"ROUND(IF(C{r}={NAIK},G{r}-L{r}/12,(I{r}-L{r})/12),-3)")}&" per bulan",IF(C{r}="Biaya","Cari rekening/metode bebas biaya","Berhenti kalau jarang dipakai")))')
    s.merah("J11:J20", '$J11="Potong hari ini"')
    s.kuning("J11:J20", '$J11="Batasi"')

    s.bagian(23, "Naskah menelepon untuk menurunkan dua tagihan")
    s.catatan("A24", "Dipilih otomatis: dua tagihan terbesar yang bertanda 'Bisa nego' di Kamus. Target 15% lebih murah adalah angka pembuka, bukan janji.")
    for n, r in ((1, 26), (2, 33)):
        kunci = f"LARGE({hb('M')},{n})"
        s.isi(f"A{r}", n, "0", tebal=True, rata="left")
        s.isi(f"B{r}", f'=IF({kunci}>0,INDEX({hb("A")},MATCH({kunci},{hb("M")},0)),"")', tebal=True)
        s.isi(f"C{r}", f"=IF({kunci}>0,ROUND({kunci},0),0)", RPS)
        kalimat = [
            f'"Buka: Halo, saya pelanggan "&B{r}&". Saat ini saya membayar "&{rp(f"C{r}")}&" per bulan dan sedang merapikan anggaran rumah."',
            f'"Minta: Apakah ada paket atau promo pelanggan lama di sekitar "&{rp(f"ROUND(C{r}*0.85,-3)")}&" per bulan dengan manfaat yang sama?"',
            '"Kalau ditolak: Saya sedang membandingkan dengan penyedia lain. Bisa disambungkan ke bagian yang menangani pelanggan yang mau berhenti?"',
            '"Kalau ditawari: Berlaku berapa bulan? Ada kontrak baru, denda, atau manfaat yang hilang?"',
            '"Tutup: Terima kasih. Tolong kirim rinciannya lewat email atau SMS. Boleh saya catat nama Anda dan nomor laporannya?"',
        ]
        for j, k in enumerate(kalimat, 1):
            s.ws.merge_cells(f"B{r+j}:K{r+j}")
            s.isi(f"B{r+j}", f'=IF($B{r}="","",{k})', wrap=True)
            s.ws.row_dimensions[r + j].height = 28
    s.ws.freeze_panes = "A3"


# ---------------------------------------------------------------- 3. Tagihan
def tagihan(wb, P, contoh):
    s = Lembar(wb, "Tagihan", "3. Kalender tagihan", "Uang masuk dan keluar per hari, tagihan yang sebaiknya digeser, dan pengingat 7 hari sebelumnya.",
               [32, 17, 14, 15, 15, 17, 15, 15, 15, 48])
    p1, p2, t1, t2, k1 = 14, 17, 22, 36, 41
    k2 = k1 + 30
    s.kartu(4, "Kalender bulan", f"={P['rencana']}", BLN)
    s.kartu(5, "Saldo awal bulan", D.SALDO_AWAL if contoh else None, RP, "Isi saldo rekening tagihan di awal bulan.", input=True)
    s.kartu(6, "Tanggal gajian utama", f"=IF(MAX(B{p1}:B{p2})>0,INDEX(C{p1}:C{p2},MATCH(MAX(B{p1}:B{p2}),B{p1}:B{p2},0)),1)", INT, "Tanggal pemasukan terbesar.")
    s.kartu(7, "Tanggal transfer tabungan", "=MOD(B6,28)+1", INT, "Sehari setelah gajian. Tabungan dan bayar utang ekstra keluar di tanggal ini.")
    s.kartu(8, "Saldo awal yang dibutuhkan", f"=ROUNDUP(MAX(0,B5-MIN(F{k1}:F{k2}))+{P['buffer']}*B{t2+1},-4)", RP, "Penurunan saldo terdalam sepanjang bulan + cadangan rekening.", tebal=True)
    s.kartu(9, "Status saldo", f'=IF(B{t2+1}=0,"Isi tagihan dulu",IF(B5>=B8,"Aman","Kurang "&{rp("B8-B5")}))')
    s.merah("B9", 'LEFT($B$9,6)="Kurang"'); s.hijau("B9", '$B$9="Aman"')
    s.kartu(10, "Selisih dengan Anggaran", f"=B{t2+1}-{batas_sifat('Tetap')}-Utang!$B$5+Utang!$B$4", RP, "Total tagihan dikurangi (batas Tetap + cicilan minimum). Kalau besar, ada tagihan yang belum dicatat atau tercatat dua kali.")

    s.bagian(12, "Pemasukan")
    s.kepala(13, ["Sumber", "Jumlah", "Tanggal", "Milik (A/B)"])
    for i, r in enumerate(range(p1, p2 + 1)):
        v = D.PEMASUKAN[i] if contoh and i < len(D.PEMASUKAN) else (None,) * 4
        for k, x, f in zip("ABCD", v, (None, RP, INT, None)):
            s.isi(f"{k}{r}", x, f, input=True)
    s.total(p2 + 1, {2}, p1, p2, sampai=4)
    s.pilihan(f"D{p1}:D{p2}", "A,B")

    s.bagian(20, "Daftar tagihan (termasuk cicilan minimum)")
    s.kepala(21, ["Tagihan", "Jumlah", "Tanggal", "Bisa autopay?", "Sudah autopay?", "Milik", "Jatuh tempo", "Pasang pengingat", "Hari sejak gajian", "Saran"])
    hari = "DAY(EOMONTH($B$4,0))"
    for i, r in enumerate(range(t1, t2 + 1)):
        v = D.TAGIHAN[i] if contoh and i < len(D.TAGIHAN) else (None,) * 6
        for k, x, f in zip("ABCDEF", v, (None, RP, INT, None, None, None)):
            s.isi(f"{k}{r}", x, f, input=True)
        s.isi(f"G{r}", f'=IF(OR(A{r}="",C{r}=""),"",$B$4+MIN(C{r},{hari})-1)', TGL)
        s.isi(f"H{r}", f'=IF(G{r}="","",G{r}-7)', TGL)
        gaji = ",".join(f"IF($C${p}>0,MOD(C{r}-$C${p},31),31)" for p in range(p1, p2 + 1))
        s.isi(f"I{r}", f'=IF(G{r}="","",MIN({gaji}))', "0")
        s.isi(f"J{r}", f'=IF(G{r}="","",IF(AND(I{r}<={P["jarak"]},OR(D{r}<>"Ya",E{r}="Ya")),"Sudah baik",IF(I{r}>{P["jarak"]},"Minta geser ke tanggal "&(MOD($B$6+1,28)+1)&". ","")&IF(AND(D{r}="Ya",E{r}<>"Ya"),"Aktifkan autopay.","")))')
    s.pilihan(f"D{t1}:E{t2}", "Ya,Tidak"); s.pilihan(f"F{t1}:F{t2}", "Bersama,A,B")
    s.kuning(f"J{t1}:J{t2}", f'LEFT($J{t1},5)="Minta"')
    s.total(t2 + 1, {2}, t1, t2, sampai=10)

    s.bagian(39, "Uang masuk dan keluar per hari")
    s.kepala(40, ["Tanggal", "Masuk", "Tagihan", "Tabungan + utang ekstra", "Belanja harian", "Saldo akhir", "Yang terjadi", None, None, None])
    harian = batas_sifat("Kebutuhan", "Keinginan", "Tak Terduga")
    for i, r in enumerate(range(k1, k2 + 1)):
        s.isi(f"A{r}", f'=IF({i}<{hari},$B$4+{i},"")', TGL, rata="left")
        tgl = lambda c: f"MIN({c},{hari})={i+1}"
        s.isi(f"B{r}", f'=IF(A{r}="",0,' + "+".join(f"IF(AND($C${p}>0,{tgl(f'$C${p}')}),$B${p},0)" for p in range(p1, p2 + 1)) + ")", RP)
        s.isi(f"C{r}", f'=IF(A{r}="",0,SUMIFS($B${t1}:$B${t2},$G${t1}:$G${t2},A{r}))', RP)
        s.isi(f"D{r}", f"=IF($B$7={i+1},{batas_sifat('Tabungan')}+Utang!$B$4,0)", RP)
        s.isi(f"E{r}", f'=IF(A{r}="",0,{harian}/{hari})', RP)
        s.isi(f"F{r}", f"={'$B$5' if i == 0 else f'F{r-1}'}+B{r}-C{r}-D{r}-E{r}", RP)
        nama = "&".join(f'IF(AND($A${p}<>"",$C${p}>0,{tgl(f"$C${p}")}),"• "&$A${p}&"  ","")' for p in range(p1, p2 + 1))
        tag = "&".join(f'IF($G${t}=A{r},"• "&$A${t}&"  ","")' for t in range(t1, t2 + 1))
        s.isi(f"G{r}", f'=IF(A{r}="","",{nama}&{tag}&IF(D{r}>0,"• Transfer tabungan",""))')
        for k in "HIJ":
            s.ws[f"{k}{r}"].border = GARIS
    s.merah(f"F{k1}:F{k2}", f"$F{k1}<0"); s.hijau(f"B{k1}:B{k2}", f"$B{k1}>0")
    s.catatan(f"A{k2+1}", "Belanja harian = batas Kebutuhan + Keinginan + Tak Terduga dibagi rata per hari.")


# ---------------------------------------------------------------- 4. Tabungan
def tabungan(wb, P, contoh):
    s = Lembar(wb, "Tabungan", "4. Rencana tujuan tabungan", "Berapa per bulan untuk tiap tujuan, mana yang didanai dulu, dan apa yang dikurangi kalau bulan seret.",
               [37, 18, 17, 15, 34, 10, 10, 15, 16, 15, 16, 20, 56, 17])
    a, z = 14, 19
    s.kartu(4, "Pemasukan rencana", "=Anggaran!$B$4", RP)
    s.kartu(5, "Batas pengeluaran + cicilan", "=Anggaran!$B$5+Anggaran!$B$6", RP)
    s.kartu(6, "Sisa bulanan", "=B4-B5", RP)
    s.kartu(7, "Uang bebas", f"=MAX(0,B6)*{P['bebas']}", RP, "Sengaja tidak ditabung. Persentasenya di Pengaturan.")
    s.kartu(8, "Siap ditabung", "=ROUNDDOWN(MAX(0,B6)-B7,-3)", RP, tebal=True)
    s.kartu(9, "Kekurangan bulan ini (isi kalau seret)", None, RP, "Contoh: 500000. Kolom N menunjukkan setoran yang tetap jalan; tujuan urutan terakhir dipotong dulu.", input=True)
    s.kartu(10, "Bulan mulai", f"={P['rencana']}", BLN)
    s.bagian(12, "Tujuan")
    s.kepala(13, ["Tujuan", "Target", "Sudah terkumpul", "Tenggat (bulan)", "Rekening/kantong terpisah", "Urutan", "Sisa bulan", "Butuh per bulan", "Setoran per bulan", "Kurang per bulan", "Perkiraan tercapai", "Status", "Transfer otomatis", "Setoran kalau seret"])
    for i, r in enumerate(range(a, z + 1)):
        v = D.TUJUAN[i] if contoh and i < len(D.TUJUAN) else ("Dana darurat" if i == 0 else None, None, None, None, None)
        s.isi(f"A{r}", v[0], input=True)
        if i == 0:
            s.isi(f"B{r}", f"=ROUNDUP({P['darurat']}*({batas_sifat('Tetap', 'Kebutuhan')}+Utang!$B$5-Utang!$B$4),-5)", RP)
        else:
            s.isi(f"B{r}", v[1], RP, input=True)
        s.isi(f"C{r}", v[2], RP, input=True)
        s.isi(f"D{r}", v[3], BLN, input=True)
        s.isi(f"E{r}", v[4], input=True)
        aktif = f'AND(A{r}<>"",B{r}>C{r})'
        if i == 0:
            s.isi(f"F{r}", f"=IF({aktif},1,0)", INT)
        else:
            q = lambda k: f"${k}${a+1}:${k}${z}"
            tenggat = lambda x: f"({x}+({x}=0)*99999)"  # tanpa tenggat = paling akhir
            s.isi(f"F{r}", f'=IF({aktif},1+$F${a}+SUMPRODUCT(({q("A")}<>"")*({q("B")}>{q("C")})*(({tenggat(q("D"))}<{tenggat(f"D{r}")})+({tenggat(q("D"))}={tenggat(f"D{r}")})*(ROW({q("D")})<ROW()))),0)', INT)
        s.isi(f"G{r}", f"=IF(F{r}=0,0,IF(D{r}=0,12,MAX(1,(YEAR(D{r})-YEAR($B$10))*12+MONTH(D{r})-MONTH($B$10)+1)))", INT)
        s.isi(f"H{r}", f"=IF(F{r}=0,0,MIN(B{r}-C{r},ROUNDUP((B{r}-C{r})/G{r},-3)))", RP)
        s.isi(f"I{r}", f'=IF(F{r}=0,0,MAX(0,MIN(H{r},$B$8-SUMIFS($H${a}:$H${z},$F${a}:$F${z},"<"&F{r},$F${a}:$F${z},">0"))))', RP, tebal=True)
        s.isi(f"J{r}", f"=H{r}-I{r}", RP)
        s.isi(f"K{r}", f'=IF(I{r}>0,EDATE($B$10,ROUNDUP((B{r}-C{r})/I{r},0)-1),"")', BLN)
        s.isi(f"L{r}", f'=IF(A{r}="","",IF(B{r}=0,"Isi target",IF(F{r}=0,"Tercapai",IF(I{r}=0,"Tunggu giliran",IF(J{r}>0,"Mundur dari tenggat","Tepat waktu")))))')
        s.isi(f"M{r}", f'=IF(I{r}>0,"Tiap tanggal "&Tagihan!$B$7&": "&{rp(f"I{r}")}&IF(E{r}="",""," ke "&E{r}),"")')
        s.isi(f"N{r}", f'=IF(F{r}=0,0,MAX(0,MIN(I{r},$I${z+1}-$B$9-SUMIFS($I${a}:$I${z},$F${a}:$F${z},"<"&F{r}))))', RP)
    s.total(z + 1, {8, 9, 10, 14}, a, z, sampai=14)
    s.hijau(f"L{a}:L{z}", f'OR($L{a}="Tepat waktu",$L{a}="Tercapai")')
    s.kuning(f"L{a}:L{z}", f'OR($L{a}="Mundur dari tenggat",$L{a}="Tunggu giliran")')
    s.catatan("A22", "Dana darurat selalu didanai pertama, lalu tujuan dengan tenggat terdekat. Target dana darurat dihitung otomatis.")
    s.isi("A24", f'=IF(J{z+1}>0,"Supaya semua tepat waktu, cari tambahan "&{rp(f"J{z+1}")}&" per bulan, atau mundurkan tenggat tujuan yang ditandai.",IF(I{z+1}>0,"Semua tujuan tepat waktu dengan setoran ini.",""))', tebal=True)
    s.ws["A24"].border = Border()
    assert z + 1 == 20  # dirujuk Anggaran


# ---------------------------------------------------------------- 5. Utang
JD1, JD2 = 9, 9 + BULAN_JADWAL - 1
U1, U2 = 12, 12 + N_UTANG - 1


def jadwal(wb, metode, kol_urut, gulir):
    s = Lembar(wb, f"Jadwal_{metode}", f"Jadwal {metode}", "Otomatis, jangan diubah. Simulasi per bulan sampai 20 tahun.", [22, 14] + [13] * 27, HELPER)
    ws = s.ws
    for r, t in ((3, "Utang"), (4, "Saldo awal"), (5, "Bunga per tahun"), (6, "Cicilan minimum"), (7, "Lunas di bulan ke- (-1 = belum)")):
        s.isi(f"A{r}", t)
    u = lambda k: f"Utang!${k}${U1}:${k}${U2}"
    blok = [[L(3 + 4 * k + j) for j in range(4)] for k in range(N_UTANG)]  # bunga, minimum, bayar, saldo
    judul = ["Bulan", "Uang ekstra"]
    for k, (b, _, _, sa) in enumerate(blok, 1):
        cari = f"MATCH({k},{u(kol_urut)},0)"
        s.isi(f"{b}3", f'=IFERROR(INDEX({u("A")},{cari}),"")', tebal=True)
        for r, src, f in ((4, "B", RP), (5, "C", PCT), (6, "D", RP)):
            s.isi(f"{b}{r}", f"=IFERROR(INDEX({u(src)},{cari})+0,0)", f)
        s.isi(f"{b}7", f'=IF({b}4=0,0,IF({sa}{JD2}>0,-1,COUNTIF({sa}{JD1}:{sa}{JD2},">0")+1))', INT)
        judul += ["Bunga", "Minimum", "Bayar", "Saldo"]
    s.kepala(8, judul + ["Total bayar", "Total bunga", "Sisa utang"])
    TB, TI, TS = L(3 + 4 * N_UTANG), L(4 + 4 * N_UTANG), L(5 + 4 * N_UTANG)
    for i, r in enumerate(range(JD1, JD2 + 1)):
        s.isi(f"A{r}", f"=EDATE(Utang!$B$6,{i})", BLN)
        s.isi(f"B{r}", f"=MAX(0,Utang!$B$5-{'-'.join(f'{m}{r}' for _, m, _, _ in blok)})" if gulir else 0, RP)
        for k, (b, m, p, sa) in enumerate(blok):
            lalu = f"{b}$4" if i == 0 else f"{sa}{r-1}"
            s.isi(f"{b}{r}", f"=ROUND({lalu}*{b}$5/12,0)", RP)
            s.isi(f"{m}{r}", f"=MIN({b}$6,{lalu}+{b}{r})", RP)
            terpakai = "".join(f"-({x[2]}{r}-{x[1]}{r})" for x in blok[:k])
            s.isi(f"{p}{r}", f"=MIN({lalu}+{b}{r},{m}{r}+MAX(0,$B{r}{terpakai}))", RP)
            s.isi(f"{sa}{r}", f"={lalu}+{b}{r}-{p}{r}", RP)
        for kol, j in ((TB, 2), (TI, 0), (TS, 3)):
            s.isi(f"{kol}{r}", "=" + "+".join(f"{x[j]}{r}" for x in blok), RP)
    ws.freeze_panes = "C9"
    return dict(bayar=TB, bunga=TI, sisa=TS)


def utang(wb, contoh):
    s = Lembar(wb, "Utang", "5. Peta pelunasan utang", "Membandingkan snowball (saldo terkecil dulu) dan avalanche (bunga tertinggi dulu).",
               [32, 18, 16, 18, 16, 12, 12, 17, 17, 17, 46])
    aktif = f"SUMPRODUCT((B{U1}:B{U2}>0)*D{U1}:D{U2})"
    s.kartu(4, "Bayar ekstra per bulan", D.UTANG_EKSTRA if contoh else None, RP, "Di atas semua cicilan minimum. Cicilan utang yang sudah lunas otomatis digulirkan ke utang berikutnya.", input=True)
    s.kartu(5, "Total untuk utang per bulan", f"=IF(SUM(B{U1}:B{U2})>0,{aktif}+B4,0)", RP, tebal=True)
    s.kartu(6, "Mulai bulan", "=Pengaturan!$B$7", BLN)
    s.isi("A7", "Urutan pelunasan")
    s.kartu(8, "Metode dipilih", "Avalanche", None, "Pilih Avalanche (bunga paling hemat) atau Snowball (cepat terasa ada yang lunas).", input=True)
    s.pilihan("B8", "Avalanche,Snowball")
    s.bagian(10, "Daftar utang")
    s.kepala(11, ["Utang", "Sisa saldo", "Bunga per tahun", "Cicilan minimum", "Bunga bulan ini", "Urutan snowball", "Urutan avalanche", "Lunas (snowball)", "Lunas (avalanche)", "Lunas (minimum saja)", "Peringatan"])
    for i, r in enumerate(range(U1, U2 + 1)):
        v = D.UTANG[i] if contoh and i < len(D.UTANG) else (None,) * 4
        for k, x, f in zip("ABCD", v, (None, RP, PCT, RP)):
            s.isi(f"{k}{r}", x, f, input=True)
        s.isi(f"E{r}", f"=ROUND(B{r}*C{r}/12,0)", RP)
        B, C = f"$B${U1}:$B${U2}", f"$C${U1}:$C${U2}"
        seri = f"(ROW({B})<ROW())"
        s.isi(f"F{r}", f"=IF(B{r}>0,1+SUMPRODUCT(({B}>0)*(({B}<B{r})+({B}=B{r})*{seri})),0)", INT)
        s.isi(f"G{r}", f"=IF(B{r}>0,1+SUMPRODUCT(({B}>0)*(({C}>C{r})+({C}=C{r})*{seri})),0)", INT)
        for k, metode, urut in (("H", "Snowball", "F"), ("I", "Avalanche", "G"), ("J", "Minimum", "G")):
            n = f"INDEX(Jadwal_{metode}!$C$7:$Z$7,4*({urut}{r}-1)+1)"
            s.isi(f"{k}{r}", f'=IF(B{r}>0,IF({n}<0,"> 20 tahun",EDATE($B$6,{n}-1)),"")', BLN, rata="right")
        s.isi(f"K{r}", f'=IF(B{r}>0,IF(D{r}<=E{r},"Cicilan minimum tidak menutup bunga: saldo tidak akan turun",IF(C{r}=0,"Bunga 0%: pastikan memang tanpa bunga","")),"")')
    s.merah(f"K{U1}:K{U2}", f'LEFT($K{U1},7)="Cicilan"')
    s.total(U2 + 1, {2, 4, 5}, U1, U2, sampai=11)
    kol = {m: jadwal(wb, m, u, g) for m, u, g in (("Snowball", "F", True), ("Avalanche", "G", True), ("Minimum", "G", False))}

    b0 = U2 + 4  # 21
    s.bagian(b0 - 1, "Perbandingan")
    s.kepala(b0, ["Cara bayar", "Total bunga", "Bulan sampai lunas", "Bebas utang", "Hemat bunga dibanding minimum"])
    for i, m in enumerate(("Snowball", "Avalanche", "Minimum"), 1):
        r, J = b0 + i, f"Jadwal_{m}!"
        sisa = f"{J}${kol[m]['sisa']}${JD1}:${kol[m]['sisa']}${JD2}"
        s.isi(f"A{r}", {"Minimum": "Minimum saja (tanpa ekstra, tanpa digulirkan)"}.get(m, m), wrap=True)
        s.isi(f"B{r}", f"=SUM({J}${kol[m]['bunga']}${JD1}:${kol[m]['bunga']}${JD2})", RP)
        s.isi(f"C{r}", f'=IF($B${U2+1}=0,0,IF({J}${kol[m]["sisa"]}${JD2}>0,"> {BULAN_JADWAL}",COUNTIF({sisa},">0")+1))', INT, rata="right")
        s.isi(f"D{r}", f'=IF(C{r}=0,"",IF(ISNUMBER(C{r}),EDATE($B$6,C{r}-1),"> 20 tahun"))', BLN, rata="right")
        s.isi(f"E{r}", f"=$B${b0+3}-B{r}", RP)
    s.ws.row_dimensions[b0 + 3].height = 28
    S, A = b0 + 1, b0 + 2
    s.isi(f"A{b0+5}", f'=IF($B${U2+1}=0,"Tidak ada utang tercatat.",IF(B{S}=B{A},"Kedua metode sama hematnya untuk utang Anda; pilih yang lebih mudah dijalani.","Avalanche lebih hemat "&{rp(f"B{S}-B{A}")}&" dibanding snowball. "&IF(B{S}-B{A}<100000,"Bedanya kecil, jadi snowball juga masuk akal kalau butuh semangat.","Pilih avalanche kalau sanggup konsisten.")))', tebal=True)
    s.ws[f"A{b0+5}"].border = Border()
    s.ws.merge_cells(f"A{b0+5}:E{b0+6}")
    s.ws[f"A{b0+5}"].alignment = Alignment(wrap_text=True, vertical="top")

    # urutan pelunasan metode terpilih, dipakai Anggaran
    nama = lambda k: f'IF($B$8="Snowball",Jadwal_Snowball!${L(3+4*k)}$3,Jadwal_Avalanche!${L(3+4*k)}$3)'
    s.isi("B7", "=" + "&".join((f'IF({nama(k)}="","",' + (f'" > "&{nama(k)})' if k else f"{nama(k)})")) for k in range(N_UTANG)))

    j0 = b0 + 19  # di bawah grafik
    s.bagian(j0 - 1, "Yang dibayar tiap bulan (24 bulan pertama, metode terpilih)")
    s.kepala(j0, ["Bulan"] + [None] * N_UTANG + ["Total dibayar", "Sisa utang"])
    pilih = lambda ref: f'IF($B$8="Snowball",Jadwal_Snowball!{ref},Jadwal_Avalanche!{ref})'
    for k in range(N_UTANG):
        s.ws[f"{L(2+k)}{j0}"] = "=" + nama(k)
    for i in range(24):
        r, q = j0 + 1 + i, JD1 + i
        s.isi(f"A{r}", f"=Jadwal_Avalanche!A{q}", BLN, rata="left")
        for k in range(N_UTANG):
            s.isi(f"{L(2+k)}{r}", "=" + pilih(f"{L(5+4*k)}{q}"), RP)
        s.isi(f"H{r}", "=" + pilih(f"{kol['Snowball']['bayar']}{q}"), RP, tebal=True)
        s.isi(f"I{r}", "=" + pilih(f"{kol['Snowball']['sisa']}{q}"), RP)
    s.catatan(f"A{j0+26}", "Bunga dihitung efektif per bulan dari sisa saldo. Untuk bunga flat (umum di kredit motor), isi bunga efektifnya. Cek juga penalti pelunasan dipercepat.")

    ch = LineChart()
    ch.title, ch.height, ch.width, ch.roundedCorners = "Sisa utang per bulan (juta Rupiah)", 8.5, 20, False
    for m, warna in (("Minimum", HELPER), ("Avalanche", BIRU), ("Snowball", "F47230")):
        kk = 5 + 4 * N_UTANG
        ch.add_data(Reference(wb[f"Jadwal_{m}"], min_col=kk, min_row=JD1, max_row=JD1 + 35))
        sr = ch.series[-1]
        sr.tx = SeriesLabel(v=m)
        sr.graphicalProperties.line.solidFill, sr.graphicalProperties.line.width, sr.smooth = warna, 25400, False
        if m == "Snowball":  # garisnya sering berimpit dengan Avalanche
            sr.graphicalProperties.line.dashStyle = "sysDash"
    ch.set_categories(Reference(wb["Jadwal_Avalanche"], min_col=1, min_row=JD1, max_row=JD1 + 35))
    ch.x_axis.number_format, ch.x_axis.tickLblSkip, ch.y_axis.number_format = "[$-421]mmm yy", 3, '#,##0.0,,'
    ch.x_axis.delete = ch.y_axis.delete = ch.legend.overlay = ch.title.overlay = False
    rapikan(ch)
    s.ws.add_chart(ch, f"G{b0-1}")


def rapikan(ch):
    """Gaya grafik: garis bantu tipis, teks abu, judul kecil, sel di sheet tersembunyi tetap digambar."""
    teks = lambda size, warna, tebal=False: RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=CharacterProperties(sz=size * 100, b=tebal, solidFill=warna, latin=DFont(typeface="Arial"))), endParaRPr=CharacterProperties())])
    ch.legend.position, ch.legend.txPr, ch.visible_cells_only = "b", teks(9, REDUP), False
    for p in ch.title.tx.rich.p:
        for r in p.r:
            r.rPr = CharacterProperties(sz=1100, b=True, solidFill=NAVY, latin=DFont(typeface="Arial"))
    for sumbu in (ch.x_axis, ch.y_axis):
        sumbu.txPr, sumbu.majorTickMark = teks(9, REDUP), "none"
        sumbu.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill="C9D1DB", w=9525))
    ch.y_axis.graphicalProperties = GraphicalProperties(ln=LineProperties(noFill=True))
    ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=GARIS_WARNA, w=9525))
    ch.graphical_properties = GraphicalProperties(ln=LineProperties(solidFill=GARIS_WARNA, w=9525))


# ---------------------------------------------------------------- 6. Cek bulanan
def cek_bulanan(wb, P):
    s = Lembar(wb, "CekBulanan", "6. Cek uang bulanan", "Rencana dibanding realisasi, satu perbaikan, dan skor yang bisa dipantau setahun.",
               [30, 16, 16, 16, 16, 14, 18, 18, 17, 44])
    kat = [(i + KT1, n, sf) for i, (n, sf) in enumerate(D.KATEGORI) if sf not in ("Pemasukan", "Abaikan")]
    t1 = 20
    t2 = t1 + len(kat) - 1
    kons = t2 - 2  # baris konsumsi terakhir; dua terakhir = utang dan tabungan
    c = P["cek"]
    ada = f"COUNTIFS({TX['bln']},$B$4)>0"
    kosong = '"Belum ada transaksi di bulan ini"'
    s.kartu(4, "Bulan yang dicek", f"={c}", BLN)
    s.ws.merge_cells("B5:H5")
    s.isi("A5", "Skor satu baris")
    s.isi("B5", f'=IF({ada},IFERROR(INDEX($H$51:$H$62,MATCH($B$4,$A$51:$A$62,0)),"Di luar catatan 12 bulan: ubah bulan pertama di A51"),{kosong})', tebal=True)
    baik = f"MAX(E{t1}:E{kons})"
    jelek = f"MIN(I{t1}:I{kons})"  # kolom bantu: kelebihan di atas toleransi
    cari = lambda x, k: f"INDEX({k}{t1}:{k}{kons},MATCH({x},{'I' if x == jelek else 'E'}{t1}:{'I' if x == jelek else 'E'}{kons},0))"
    teks = {
        6: ("Yang berjalan baik", f'IF({baik}>0,{cari(baik, "A")}&" di bawah batas "&{rp(baik)}&". ","")&IF(D{t2}>=C{t2},"Tabungan sesuai rencana. ","")&IF(D{t2-1}>=C{t2-1},"Cicilan utang sesuai rencana.","")'),
        7: ("Kategori yang jebol", f'IF({jelek}<0,{cari(jelek, "A")}&" lewat "&{rp(f"-{jelek}")}&" dari batas","Tidak ada")'),
        8: ("Satu perbaikan bulan depan", f'IF({jelek}>=0,"Pertahankan. Pindahkan sisa ke tujuan tabungan urutan pertama.",IF({cari(jelek, "B")}="Keinginan","Taruh jatah "&{cari(jelek, "A")}&" di dompet digital terpisah: "&{rp(f"ROUNDDOWN({cari(jelek, chr(72))}/4,-3)")}&" per minggu, berhenti kalau habis.",IF({cari(jelek, "B")}="Kebutuhan","Belanja "&{cari(jelek, "A")}&" sekali seminggu pakai daftar, maksimal "&{rp(f"ROUNDDOWN({cari(jelek, chr(72))}/4,-3)")}&" per minggu.",IF({cari(jelek, "B")}="Tak Terduga","Isi ulang cadangan Tak Terduga sebelum belanja Keinginan.","Hubungi penyedia "&{cari(jelek, "A")}&" dan cek paket atau tarif yang lebih murah."))))'),
    }
    for r, (l, f) in teks.items():
        s.ws.merge_cells(f"B{r}:H{r}")
        s.isi(f"A{r}", l); s.isi(f"B{r}", f"=IF({ada},{f},{kosong})", wrap=True)
        s.ws.row_dimensions[r].height = 28
    masuk = [r for r, (_, sf) in enumerate(D.KATEGORI, KT1) if sf == "Pemasukan"]
    s.kartu(9, "Pemasukan bulan ini", "=" + "+".join(f'IF(Anggaran!$A${r}="",0,{neto(f"Anggaran!$A${r}", "$B$4", "Pemasukan")})' for r in masuk), RP)
    s.kartu(10, "Pengeluaran bulan ini", f"=SUM(D{t1}:D{kons})", RP)
    s.kartu(11, "Tabungan bertambah", f"=D{t2}", RP)
    s.kartu(12, "Dibayarkan ke utang", f"=D{t2-1}", RP, "Termasuk bunga.")
    s.kartu(13, "Biaya mengejutkan", f'=SUMIFS(D{t1}:D{kons},B{t1}:B{kons},"Tak Terduga")+SUMIFS(D{t1}:D{kons},C{t1}:C{kons},0,B{t1}:B{kons},"<>Tak Terduga")', RP, "Tak Terduga + kategori yang tidak punya batas.")
    s.kartu(14, "Belum dikategorikan", f"=SUMIFS({TX['keluar']},{TX['kat']},\"Belum dikategorikan\",{TX['bln']},$B$4)", RP, "Harus nol sebelum mempercayai skor. Tambahkan kata kuncinya di Kamus.")
    s.merah("B14", "$B$14>0")
    s.kartu(15, "Sisa kas bulan ini", "=B9-B10-B11-B12-B14", RP, total=True)
    s.bagian(17, "Rencana dibanding realisasi")
    s.catatan("A18", "Kolom terakhir adalah usul rencana baru. Kalau setuju, ketik angkanya di Anggaran kolom H.")
    s.kepala(19, ["Kategori", "Sifat", "Rencana", "Realisasi", "Selisih", "Terpakai", "Status", "Usul batas baru", "Di atas toleransi"])
    for r, (src, _, sf) in enumerate(kat, t1):
        s.isi(f"A{r}", f'=IF(Anggaran!A{src}="","",Anggaran!A{src})')
        s.isi(f"B{r}", f'=IF(A{r}="","","{sf}")')
        s.isi(f"C{r}", f"=Anggaran!I{src}", RP)
        s.isi(f"D{r}", f'=IF(A{r}="",0,{neto(f"$A{r}", "$B$4", sf)})', RP)
        s.isi(f"E{r}", f"=C{r}-D{r}", RP)
        s.isi(f"F{r}", f"=IF(C{r}>0,D{r}/C{r},0)", PCT)
        if sf in ("Utang", "Tabungan"):
            s.isi(f"G{r}", f'=IF(OR(A{r}="",NOT({ada})),"",IF(D{r}>=C{r},"Tercapai","Kurang"))')
            s.isi(f"H{r}", f"=C{r}", RP)
        else:
            s.isi(f"G{r}", f'=IF(OR(A{r}="",NOT({ada})),"",IF(D{r}<=C{r},"Aman",IF(D{r}<=C{r}*(1+{P["toleransi"]}),"Sedikit lewat","Jebol")))')
            naik = {"Tetap": f"ROUNDUP(D{r},-4)", "Kebutuhan": f"ROUNDUP((C{r}+D{r})/2,-4)"}.get(sf, f"C{r}")
            turun = f"C{r}" if sf == "Tak Terduga" else f"IF(D{r}<0.8*C{r},ROUNDUP((C{r}+D{r})/2,-4),C{r})"
            s.isi(f"H{r}", f"=IF({ada},IF(D{r}>C{r},{naik},{turun}),C{r})", RP)
            s.isi(f"I{r}", f'=IF(G{r}="Jebol",E{r},0)', RP)
    s.total(t2 + 1, {3, 4, 5, 8}, t1, t2, sampai=8)
    s.kuning(f"G{t1}:G{t2}", f'$G{t1}="Sedikit lewat"')
    s.pudar(f"A{t1}:H{t2}", f'$A{t1}=""')
    s.merah(f"G{t1}:G{t2}", f'OR($G{t1}="Jebol",$G{t1}="Kurang")'); s.hijau(f"G{t1}:G{t2}", f'OR($G{t1}="Aman",$G{t1}="Tercapai")')
    s.isi(f"A{t2+2}", f'="Rencana baru menyisakan "&{rp(f"Anggaran!$B$4-H{t2+1}")}&" dari pemasukan rencana."'); s.ws[f"A{t2+2}"].border = Border()
    s.ws.column_dimensions["I"].outlineLevel, s.ws.column_dimensions["I"].hidden = 1, True
    assert t2 + 2 < 47

    s.bagian(47, "Skor sepanjang tahun")
    s.catatan("A48", "Skor 0-100 = 40 x kategori yang sesuai batas + 30 x tabungan + 20 x utang (dibanding rencana, maksimal 100%) + 10 bila kas tidak minus. Memakai batas yang berlaku sekarang.")
    s.kepala(50, ["Bulan", "Pemasukan", "Pengeluaran", "Tabungan", "Utang dibayar", "Kategori sesuai batas", "Skor", "Satu baris", None, None])
    for i, r in enumerate(range(51, 63)):
        s.isi(f"A{r}", f"=EDATE({P['dasar']},3)" if i == 0 else f"=EDATE(A{r-1},1)", BLN, rata="left")
        kol = L(3 + i)
        neto_bln, sifat_bln = (f"Hitung_Bulanan!${k}${HB1}:${k}${HB2}" for k in (kol, "B"))
        pakai = lambda *sf: "=" + "+".join(f'SUMIFS({neto_bln},{sifat_bln},"{x}")' for x in sf)
        K = ("Tetap", "Kebutuhan", "Keinginan", "Tak Terduga")
        s.isi(f"B{r}", pakai("Pemasukan"), RP)
        s.isi(f"C{r}", pakai(*K), RP)
        s.isi(f"D{r}", pakai("Tabungan"), RP)
        s.isi(f"E{r}", pakai("Utang"), RP)
        sf = pilih_sifat(K)
        ada_r = f"COUNTIFS({TX['bln']},$A{r})>0"
        s.isi(f"F{r}", f'=IF({ada_r},SUMPRODUCT({sf}*({KAT}<>"")*({neto_bln}<={BATAS}*(1+{P["toleransi"]})))/MAX(1,SUMPRODUCT({sf}*({KAT}<>""))),0)', PCT)
        rasio = lambda x, sfx: f"IF({batas_sifat(sfx)}>0,MAX(0,MIN(1,{x}/{batas_sifat(sfx)})),1)"
        s.isi(f"G{r}", f'=IF({ada_r},ROUND(40*F{r}+30*{rasio(f"D{r}", "Tabungan")}+20*{rasio(f"E{r}", "Utang")}+10*(B{r}>=C{r}+D{r}+E{r}),0),"")', "0", tebal=True)
        s.isi(f"H{r}", f'=IF(G{r}="","",{bln(f"A{r}")}&": "&G{r}&"/100, keluar "&{rp(f"C{r}")}&", nabung "&{rp(f"D{r}")})')
        s.ws[f"J{r}"].border = GARIS
    s.ws.freeze_panes = "A3"
    return {src: r for r, (src, _, _) in enumerate(kat, t1)}


def hitung_bulanan(wb, P):
    """Neto per kategori per bulan. Dipisah karena SUMIFS di Google Sheets tidak menerima larik kriteria."""
    s = Lembar(wb, "Hitung_Bulanan", "Perhitungan CekBulanan", "Otomatis, jangan diubah. Jumlah bersih per kategori untuk 12 bulan catatan skor.", [30, 16] + [14] * 12 + [16, 16, 16], HELPER)
    s.kepala(4, ["Kategori", "Sifat"] + [None] * 12 + ["Jumlah transaksi", "Pengeluaran bulan dicek", "Kunci urut"])
    for i in range(12):
        c = s.ws.cell(4, 3 + i, f"=CekBulanan!$A${51 + i}")
        c.number_format = BLN
    for r, (_, sifat) in enumerate(D.KATEGORI, HB1):
        src = KT1 + r - HB1
        s.isi(f"A{r}", f'=IF(Anggaran!A{src}="","",Anggaran!A{src})')
        s.isi(f"B{r}", f"=Anggaran!B{src}")
        for i in range(12):
            k = L(3 + i)
            s.isi(f"{k}{r}", f'=IF($A{r}="",0,{neto(f"$A{r}", f"{k}$4", sifat)})', RP)
        s.isi(f"O{r}", f'=IF($A{r}="",0,COUNTIF({TX["kat"]},$A{r}))', INT)
        s.isi(f"P{r}", f'=IF($A{r}="",0,{neto(f"$A{r}", P["cek"], sifat)})' if sifat in KONSUMSI else 0, RP)
        s.isi(f"Q{r}", f"=IF(P{r}>0,P{r}+(1000-ROW())/1000000,0)", RP)
    s.ws.freeze_panes = "C5"


# ---------------------------------------------------------------- 7. Bersama
def bersama(wb, P, contoh):
    s = Lembar(wb, "Bersama", "7. Anggaran bersama", "Dua pilihan pembagian yang adil, daftar tagihan bersama, uang pribadi, dan catatan patungan.",
               [40, 17, 14, 17, 17, 17, 17])
    na, nb = P["a"], P["b"]
    s.kepala(4, ["", None, None, "Total"])
    s.ws["B4"], s.ws["C4"] = f"={na}", f"={nb}"
    s.ws.column_dimensions["C"].width = 17
    gaji = lambda x: f'SUMIFS(Tagihan!$B$14:$B$17,Tagihan!$D$14:$D$17,"{x}")'
    b1, b2 = 21, 41

    def baris(r, l, a, b, f=RP, tot=True, tebal=False):
        f = RPS if tebal else f
        s.isi(f"A{r}", l, tebal=tebal); s.isi(f"B{r}", a, f, tebal=tebal); s.isi(f"C{r}", b, f, tebal=tebal)
        s.isi(f"D{r}", f"=B{r}+C{r}" if tot else None, f, tebal=tebal)
    baris(5, "Pemasukan", f"={gaji('A')}", f"={gaji('B')}")
    baris(6, "Porsi pemasukan", "=IF($D$5>0,B5/$D$5,0.5)", "=1-B6", PCT)
    baris(8, "Pilihan 1 (50:50): bayar", f"=D{b2+1}", f"=E{b2+1}")
    baris(9, "Pilihan 1: uang pribadi per bulan", "=B5-B8", "=C5-C8", tebal=True)
    baris(10, "Pilihan 2 (sesuai porsi gaji): bayar", f"=F{b2+1}", f"=G{b2+1}")
    baris(11, "Pilihan 2: uang pribadi per bulan", "=B5-B10", "=C5-C10", tebal=True)
    s.merah("B9:C9", "B9<0"); s.merah("B11:C11", "B11<0")
    s.isi("A13", "Saran"); s.ws.merge_cells("B13:G13")
    s.isi("B13", '=IF(OR(B5=0,C5=0),"Isi pemasukan A dan B di Tagihan",IF(MIN(B9:C9)<0,"Pilihan 2: dengan 50:50 salah satu kekurangan uang",IF(MAX(B6:C6)>0.55,"Pilihan 2: gaji berbeda cukup jauh, porsi gaji lebih adil","Pilihan 1: gaji hampir sama, 50:50 lebih sederhana")))', tebal=True)
    s.isi("A14", "Pilihan yang dipakai (1 atau 2)"); s.isi("B14", 2, "0", input=True); s.pilihan("B14", "1,2")
    s.catatan("A15", "Uang pribadi = sisa setelah bagian bersama dan tagihan sendiri; pakai untuk kategori Keinginan masing-masing tanpa perlu lapor.")
    s.bagian(18, "Daftar biaya bersama")
    s.catatan("A19", "Tagihan terisi dari sheet Tagihan. Tiga baris krem di bawah untuk biaya lain. Milik A atau B = dibayar penuh oleh orang itu.")
    s.kepala(20, ["Biaya", "Jumlah", "Milik", None, None, None, None])
    for k, n, p in (("D", na, "1"), ("E", nb, "1"), ("F", na, "2"), ("G", nb, "2")):
        s.ws[f"{k}20"] = f'="Pilihan {p}: "&{n}'
    otomatis = [("Belanja Kebutuhan (Anggaran)", f"={batas_sifat('Kebutuhan')}"), ("Tabungan bersama", f"={batas_sifat('Tabungan')}"), ("Bayar utang ekstra", "=Utang!$B$4+0")]
    for i, r in enumerate(range(b1, b2 + 1)):
        if i < 15:
            t = 22 + i
            s.isi(f"A{r}", f'=IF(Tagihan!A{t}="","",Tagihan!A{t})'); s.isi(f"B{r}", f"=Tagihan!B{t}", RP)
            s.isi(f"C{r}", f'=IF(Tagihan!A{t}="","",IF(Tagihan!F{t}="","Bersama",Tagihan!F{t}))')
        elif i < 18:
            s.isi(f"A{r}", otomatis[i - 15][0]); s.isi(f"B{r}", otomatis[i - 15][1], RP); s.isi(f"C{r}", "Bersama", input=True)
        else:
            s.isi(f"A{r}", None, input=True); s.isi(f"B{r}", None, RP, input=True); s.isi(f"C{r}", "Bersama", input=True)
        for ka, kb, porsi in (("D", "E", "0.5"), ("F", "G", "$B$6")):
            s.isi(f"{ka}{r}", f'=IF(C{r}="A",B{r},IF(C{r}="B",0,B{r}*{porsi}))', RP)
            s.isi(f"{kb}{r}", f"=B{r}-{ka}{r}", RP)
    s.pilihan(f"C{b1+15}:C{b2}", "Bersama,A,B")
    s.pudar(f"A{b1}:G{b1+14}", f'$A{b1}=""')
    s.total(b2 + 1, {2, 4, 5, 6, 7}, b1, b2, sampai=7)

    s.bagian(45, "Agenda ngobrol uang bulanan (30 menit)")
    for i, t in enumerate(["Mulai dari satu hal yang berjalan baik (lihat CekBulanan).", "Bacakan skor bulan ini dan kategori yang jebol, tanpa mencari siapa yang salah.",
                           "Selesaikan patungan: siapa transfer ke siapa (tabel di bawah).", "Cek tagihan bulan depan dan pengingatnya (lihat Tagihan).",
                           "Cek kemajuan tujuan bersama dan utang (lihat Tabungan dan Utang).", "Sepakati satu perubahan saja untuk bulan depan, lalu tentukan tanggal ngobrol berikutnya."], 1):
        s.isi(f"A{45+i}", f"{i}. {t}"); s.ws[f"A{45+i}"].border = Border()
    s.bagian(54, "Catatan patungan")
    c1, c2 = 61, 120
    pa = f'IF($B$14=1,0.5,$B$6)'
    s.kartu(55, "Total dibayar", f'=SUM(C{c1}:C{c2})', RP)
    s.isi("A56", f'="Dibayar "&{na}'); s.isi("B56", f'=SUMIFS(C{c1}:C{c2},D{c1}:D{c2},"A")', RPS)
    s.isi("A57", f'="Seharusnya ditanggung "&{na}'); s.isi("B57", f"=ROUND(B55*{pa},0)", RPS)
    s.isi("A58", "Penyelesaian"); s.ws.merge_cells("B58:G58")
    s.isi("B58", f'=IF(COUNTA(C{c1}:C{c2})<>COUNTIF(D{c1}:D{c2},"A")+COUNTIF(D{c1}:D{c2},"B"),"Isi kolom Dibayar oleh dengan A atau B",IF(B56=B57,"Impas",IF(B56>B57,{nb}&" transfer "&{rp("B56-B57")}&" ke "&{na},{na}&" transfer "&{rp("B57-B56")}&" ke "&{nb})))', tebal=True)
    s.kepala(60, ["Untuk apa", "Tanggal", "Jumlah", "Dibayar oleh (A/B)"])
    for i, r in enumerate(range(c1, c2 + 1)):
        v = D.PATUNGAN[i] if contoh and i < len(D.PATUNGAN) else (None,) * 4
        for k, x, f in (("A", v[1], None), ("B", v[0], TGL), ("C", v[2], RP), ("D", v[3], None)):
            s.isi(f"{k}{r}", x, f, input=True)
    s.pilihan(f"D{c1}:D{c2}", "A,B")


# ---------------------------------------------------------------- Laporan
KODE = {"Pemasukan": "4-1", "Tetap": "5-1", "Kebutuhan": "5-2", "Keinginan": "5-3", "Tak Terduga": "5-4", "Utang": "2-1", "Tabungan": "1-2"}


def laporan(wb, P, baris_cek):
    s = Lembar(wb, "Laporan", "Laporan realisasi anggaran", None, [12, 44, 19, 19, 19, 13], BIRU, satu_halaman=True)
    c = P["cek"]
    s.ws["A2"] = f'="Untuk bulan yang berakhir "&DAY(EOMONTH({c},0))&" "&CHOOSE(MONTH({c}),{NAMA_PENUH})&" "&YEAR({c})&"  |  disajikan dalam Rupiah"'
    s.kepala(4, ["Kode akun", "Uraian", "Anggaran", "Realisasi", "Selisih", "Realisasi %"])
    r = 5

    def baris(kode, nama, a, b, arah, gaya=None):
        """arah 1: lebih besar lebih baik; -1: lebih kecil lebih baik."""
        nonlocal r
        fmt, tebal = (RPS, True) if gaya else (RP, False)
        s.isi(f"A{r}", kode, tebal=tebal); s.isi(f"B{r}", nama, tebal=tebal)
        s.isi(f"C{r}", a, fmt, tebal=tebal); s.isi(f"D{r}", b, fmt, tebal=tebal)
        s.isi(f"E{r}", f"=D{r}-C{r}" if arah > 0 else f"=C{r}-D{r}", fmt, tebal=tebal)
        s.isi(f"F{r}", f"=IF(C{r}>0,D{r}/C{r},0)", PCT, tebal=tebal)
        if gaya:
            s.garis_total(r, 6, gaya)
        else:
            s.ws[f"B{r}"].alignment = Alignment(horizontal="left", vertical="center", indent=2)
        r += 1
        return r - 1

    def judul(teks):
        nonlocal r
        s.isi(f"A{r}", teks)
        s.ws[f"A{r}"].font, s.ws[f"A{r}"].border = huruf(10, NAVY, bold=True), Border()
        s.ws.row_dimensions[r].height = 24
        r += 1

    def kelompok(sifat, label, arah):
        r1 = r
        anggota = [x for _, x in D.KATEGORI if x == sifat]
        for n, src in enumerate((x for x, (_, sf) in enumerate(D.KATEGORI, KT1) if sf == sifat), 1):
            real = f"=CekBulanan!D{baris_cek[src]}" if src in baris_cek else f'=IF(Anggaran!$A{src}="",0,{neto(f"Anggaran!$A{src}", c, sifat)})'
            baris(f'=IF(Anggaran!A{src}="","","{KODE[sifat]}{n:02d}")', f'=IF(Anggaran!A{src}="","",Anggaran!A{src})', f"=Anggaran!I{src}", real, arah)
        if len(anggota) == 1:
            return r1
        return baris(None, label, f"=SUM(C{r1}:C{r-1})", f"=SUM(D{r1}:D{r-1})", arah, GARIS_SUBTOTAL)

    judul("PEMASUKAN")
    masuk = kelompok("Pemasukan", "Jumlah pemasukan", 1)
    judul("PENGELUARAN")
    sub = [kelompok(x, "Jumlah " + {"Tetap": "biaya tetap"}.get(x, x.lower()), -1) for x in KONSUMSI]
    luar = baris(None, "Jumlah pengeluaran", *("=" + "+".join(f"{k}{x}" for x in sub) for k in "CD"), -1, GARIS_TOTAL)
    surplus = baris(None, "Surplus sebelum utang dan tabungan", *(f"={k}{masuk}-{k}{luar}" for k in "CD"), 1, GARIS_TOTAL)
    judul("PENGGUNAAN SURPLUS")
    utang_, tab = kelompok("Utang", "Jumlah utang", 1), kelompok("Tabungan", "Jumlah tabungan", 1)
    belum = baris(None, "Belum dikategorikan", 0, "=CekBulanan!B14", -1)
    akhir = baris(None, "SISA KAS BULAN INI", *(f"={k}{surplus}-{k}{utang_}-{k}{tab}-{k}{belum}" for k in "CD"), 1, GARIS_TOTAL)
    s.warnai(f"E5:E{akhir}", "AND(ISNUMBER($E5),$E5<0)", None, "9C1C12")
    s.pudar(f"A5:F{akhir}", 'AND($A5="",$B5="")')
    s.catatan(f"A{r+1}", "Selisih positif berarti lebih baik dari anggaran; dalam kurung berarti lebih buruk.")
    s.catatan(f"A{r+2}", "Transfer antar rekening tidak dihitung sebagai pemasukan maupun pengeluaran.")
    s.isi(f"A{r+3}", f'=IF(ABS(D{akhir}-CekBulanan!B15)+ABS(C{akhir}-Anggaran!B8)<1,"Kontrol: cocok dengan CekBulanan dan Anggaran.","Kontrol: TIDAK COCOK dengan CekBulanan atau Anggaran, ada rumus yang tertimpa.")')
    s.ws[f"A{r+3}"].font, s.ws[f"A{r+3}"].border = huruf(9, REDUP), Border()
    s.merah(f"A{r+3}", f'ISNUMBER(SEARCH("TIDAK",$A{r+3}))')
    s.ws.freeze_panes, s.ws.print_title_rows = "A5", "1:4"
    s.ws.page_setup.orientation = "portrait"


# ---------------------------------------------------------------- Dasbor
def dasbor(wb, P):
    c = P["cek"]
    s = Lembar(wb, "Dasbor", "Dasbor keuangan rumah tangga", f'="Posisi "&{bln(c)}&". Ganti bulan di Pengaturan > Bulan yang dicek."', [15, 15, 2, 15, 15, 2, 15, 15, 2, 15, 15, 2, 15, 15], BIRU, satu_halaman=True)
    ws = s.ws
    ws.page_setup.orientation = "portrait"
    persen = lambda a, b: f'IF({b}>0,FIXED(100*{a}/{b},0)&"% dari "&{rp(b)},"Belum ada rencana")'
    kartu = [
        ("A", "Pemasukan", "=CekBulanan!B9", RPK, "=" + persen("CekBulanan!B9", "Anggaran!B4")),
        ("D", "Pengeluaran", "=CekBulanan!B10", RPK, "=" + persen("CekBulanan!B10", "Anggaran!B5")),
        ("G", "Tabungan", "=CekBulanan!B11", RPK, "=" + persen("CekBulanan!B11", "Anggaran!B7")),
        ("J", "Sisa kas", "=CekBulanan!B15", RPK, "Setelah utang dan tabungan"),
        ("M", "Skor bulan ini", '=IFERROR(INDEX(CekBulanan!$G$51:$G$62,MATCH(CekBulanan!$B$4,CekBulanan!$A$51:$A$62,0)),"")', "0", "Dari 100"),
    ]
    for k, label, v, f, sub in kartu:
        k2 = chr(ord(k) + 1)
        for r, isi, font, rata in ((4, label, huruf(9, REDUP, bold=True), "bottom"), (5, v, huruf(18, NAVY, bold=True), "center"), (6, sub, huruf(9, REDUP), "top")):
            ws.merge_cells(f"{k}{r}:{k2}{r}")
            x = ws[f"{k}{r}"]
            x.value, x.font, x.alignment = isi, font, Alignment(horizontal="left", vertical=rata, indent=1)
            for q in (k, k2):
                ws[f"{q}{r}"].fill = ISI(ABU)
        ws[f"{k}5"].number_format = f
        for q in (k, k2):
            ws[f"{q}4"].border = Border(top=sisi("medium"))
    ws.row_dimensions[4].height, ws.row_dimensions[5].height, ws.row_dimensions[6].height = 24, 32, 22
    s.merah("J5", "$J$5<0")

    def lebar(r, k1, k2):
        """Garis bawah menerus melewati kolom sela."""
        for i in range(ws[f"{k1}1"].column, ws[f"{k2}1"].column + 1):
            ws.cell(r, i).border = GARIS

    s.bagian(8, "Catatan bulan ini")
    for r, (label, src) in enumerate((("Yang berjalan baik", "B6"), ("Kategori yang jebol", "B7"), ("Satu perbaikan", "B8")), 9):
        s.isi(f"A{r}", label, tebal=True)
        ws.merge_cells(f"D{r}:N{r}")
        s.isi(f"D{r}", f"=CekBulanan!{src}", wrap=True)
        lebar(r, "A", "N")
        ws.row_dimensions[r].height = 22

    s.bagian(31, "Pengeluaran terbesar")
    kepala = [None] * 14
    kepala[0], kepala[3], kepala[4], kepala[6], kepala[7], kepala[9] = "Kategori", "Realisasi", "Batas", "Sisa batas", "Terpakai", "Status"
    s.kepala(32, kepala)
    hb = lambda k: f"Hitung_Bulanan!${k}${HB1}:${k}${HB2}"
    for i, r in enumerate(range(33, 41), 1):
        kunci = f"LARGE({hb('Q')},{i})"
        ambil = lambda rng, kosong: f"=IF({kunci}>0,INDEX({rng},MATCH({kunci},{hb('Q')},0)),{kosong})"
        s.isi(f"A{r}", ambil(hb("A"), '""'))
        s.isi(f"D{r}", ambil(hb("P"), "0"), RP); s.isi(f"E{r}", ambil(BATAS, "0"), RP)
        s.isi(f"G{r}", f"=E{r}-D{r}", RP); s.isi(f"H{r}", f"=IF(E{r}>0,D{r}/E{r},0)", PCT)
        s.isi(f"J{r}", f'=IF(A{r}="","",IF(D{r}<=E{r},"Aman",IF(D{r}<=E{r}*(1+{P["toleransi"]}),"Sedikit lewat","Jebol")))')
        lebar(r, "A", "N")
    s.merah("J33:J40", '$J33="Jebol"'); s.hijau("J33:J40", '$J33="Aman"'); s.kuning("J33:J40", '$J33="Sedikit lewat"')

    s.bagian(42, "Posisi keuangan")
    kepala = [None] * 14
    kepala[0], kepala[3], kepala[6] = "Pos", "Jumlah", "Keterangan"
    s.kepala(43, kepala)
    S, A = 22, 23  # baris Snowball dan Avalanche di Utang
    bebas = f'IF(Utang!$B$8="Snowball",Utang!$D${S},Utang!$D${A})'
    pos = [
        ("Sisa utang", f"=Utang!$B${U2+1}", f'=IF(Utang!$B${U2+1}=0,"Tidak ada utang tercatat.",IF(ISNUMBER({bebas}),"Lunas semua "&{bln(bebas)}&" dengan metode "&Utang!$B$8&".","Belum lunas dalam 20 tahun: naikkan pembayaran."))'),
        ("Dana darurat terkumpul", "=Tabungan!$C$14+0", '=IF(Tabungan!$B$14>0,FIXED(100*Tabungan!$C$14/Tabungan!$B$14,0)&"% dari target "&' + rp("Tabungan!$B$14") + '&".","Isi Transaksi dulu.")'),
        ("Setoran tabungan per bulan", "=Tabungan!$I$20", '=IF(Tabungan!$J$20>0,"Kurang "&' + rp("Tabungan!$J$20") + '&" per bulan supaya semua tujuan tepat waktu.",IF(Tabungan!$I$20>0,"Semua tujuan tepat waktu.","Belum ada setoran."))'),
        ("Tagihan bulan depan", f"=Tagihan!$B$37", "=\"Saldo awal rekening: \"&Tagihan!$B$9&\".\""),
        ("Potensi hemat setahun", "=Kebocoran!$E$5", '=IF(Kebocoran!$B$11="","Belum ada kebocoran yang terbaca.","Terbesar: "&Kebocoran!$B$11&", "&' + rp("Kebocoran!$I$11") + '&" per tahun.")'),
    ]
    for r, (a, v, ket) in enumerate(pos, 44):
        s.isi(f"A{r}", a); s.isi(f"D{r}", v, RPS, tebal=True)
        ws.merge_cells(f"G{r}:N{r}")
        s.isi(f"G{r}", ket)
        lebar(r, "A", "N")

    s.bagian(50, "Data grafik")
    kepala = [None] * 14
    kepala[0], kepala[1], kepala[3], kepala[6], kepala[7], kepala[9] = "Bulan", "Pemasukan", "Pengeluaran", "Kelompok", "Batas", "Realisasi"
    s.kepala(51, kepala)
    for i, r in enumerate(range(52, 58)):
        b = f"EDATE(MAX({P['dasar']},EDATE({c},-5)),{i})"
        s.isi(f"A{r}", "=" + bln(b), rata="left")  # teks, supaya nama bulan di grafik selalu Indonesia
        dasar, lanjut = f"MATCH({b},Anggaran!$C$14:$E$14,0)", f"MATCH({b},Hitung_Bulanan!$C$4:$N$4,0)"
        jml = lambda *sf: "+".join(f'IFERROR(SUMIFS(INDEX(Anggaran!$C${KT1}:$E${KT2},0,{dasar}),{SIFAT},"{x}"),IFERROR(SUMIFS(INDEX(Hitung_Bulanan!$C${HB1}:$N${HB2},0,{lanjut}),{hb("B")},"{x}"),0))' for x in sf)
        s.isi(f"B{r}", "=" + jml("Pemasukan"), RP); s.isi(f"D{r}", "=" + jml(*KONSUMSI), RP)
        lebar(r, "A", "E")
    for r, sf in enumerate((*KONSUMSI, "Utang", "Tabungan"), 52):
        s.isi(f"G{r}", sf); s.isi(f"H{r}", f"={batas_sifat(sf)}", RP)
        s.isi(f"J{r}", f'=SUMIFS(CekBulanan!$D$20:$D$41,CekBulanan!$B$20:$B$41,"{sf}")', RP)
        lebar(r, "G", "K")

    def batang(judul, deret, kat, sel):
        ch = BarChart()
        ch.type, ch.title, ch.gapWidth, ch.overlap, ch.roundedCorners = "col", judul, 70, -5, False
        ch.width, ch.height = 14.8, 10.6
        for kol, nama, warna in deret:
            ch.add_data(Reference(ws, min_col=kol, min_row=52, max_row=57))
            ch.series[-1].tx, ch.series[-1].graphicalProperties = SeriesLabel(v=nama), GraphicalProperties(solidFill=warna, ln=LineProperties(noFill=True))
        ch.set_categories(Reference(ws, min_col=kat, min_row=52, max_row=57))
        ch.x_axis.number_format, ch.y_axis.number_format = "[$-421]mmm yyyy", "#,##0.0,,"
        ch.x_axis.delete = ch.y_axis.delete = ch.legend.overlay = ch.title.overlay = False
        rapikan(ch)
        ws.add_chart(ch, sel)
    batang("Pemasukan dan pengeluaran (juta Rupiah)", ((2, "Pemasukan", BIRU), (4, "Pengeluaran", "F47230")), 1, "A13")
    batang("Batas dibanding realisasi (juta Rupiah)", ((8, "Batas", "C3CBD6"), (10, "Realisasi", BIRU)), 7, "H13")
    ws.freeze_panes = "A3"


# ---------------------------------------------------------------- Petunjuk
def petunjuk(wb, contoh):
    s = Lembar(wb, "Petunjuk", "Anggaran Rumah Tangga", "DATA CONTOH FIKTIF. Lihat cara kerjanya di sini, lalu isi versi kosong dengan data Anda." if contoh else "Versi kosong, siap diisi.", [30, 90, 16], BIRU, satu_halaman=True)
    s.bagian(4, "Cara pakai")
    for i, t in enumerate([
        "Google Sheets: ubah File > Setelan > Lokal ke Indonesia. Lalu isi bulan dasar dan nama di Pengaturan.",
        "Transaksi: tempel mutasi rekening 3 bulan. Hapus nomor rekening dan kartu dulu.",
        "Lihat pemeriksaan di bawah. Kalau ada yang belum dikategorikan, tambah kata kuncinya di Kamus.",
        "Utang, Tagihan, Tabungan: isi sel krem.",
        "Anggaran: periksa batas yang disarankan, timpa di kolom H kalau perlu.",
        "Tiap akhir bulan: tempel mutasi baru di bawah yang lama, majukan 'Bulan yang dicek', buka CekBulanan."], 1):
        s.isi(f"A{4+i}", f"Langkah {i}", tebal=True); s.isi(f"B{4+i}", t); s.ws[f"C{4+i}"].border = GARIS
    s.bagian(12, "Arti warna")
    s.isi("A13", "Krem, huruf biru", input=True); s.isi("B13", "Sel yang Anda isi")
    s.isi("A14", "Huruf hitam"); s.isi("B14", "Rumus. Jangan ditimpa. Angka minus ditulis dalam kurung, nol ditulis strip.")
    s.bagian(16, "Pemeriksaan data")
    s.kepala(17, ["Periksa", "Kalau tidak nol", "Jumlah"])
    T = lambda k: f"Transaksi!${k}${TX1}:${k}${TX2}"
    cek = [
        ("Belum dikategorikan", "Tambah kata kunci di Kamus atau isi kolom E di Transaksi", f'COUNTIF({T("F")},"Belum dikategorikan")'),
        ("Tanggal tidak terbaca", "Ketik ulang sebagai tanggal; teks tidak ikut dihitung", f'SUMPRODUCT(({T("B")}<>"")*(1-ISNUMBER({T("A")})))'),
        ("Jumlah bukan angka", "Hapus 'Rp', spasi, dan tanda baca dari jumlah", f'SUMPRODUCT(({T("C")}<>"")*(1-ISNUMBER({T("C")})))+SUMPRODUCT(({T("D")}<>"")*(1-ISNUMBER({T("D")})))'),
        ("Kategori tidak dikenal", "Samakan nama kategori di Kamus/Transaksi dengan Anggaran, tanpa nama dobel", f'ABS(SUMPRODUCT(({T("F")}<>"")*({T("F")}<>"Belum dikategorikan"))-SUM(Hitung_Bulanan!$O${HB1}:$O${HB2}))'),
    ]
    for r, (a, b, f) in enumerate(cek, 18):
        s.isi(f"A{r}", a); s.isi(f"B{r}", b); s.isi(f"C{r}", "=" + f, "0", tebal=True)
    s.merah("C18:C21", "C18>0"); s.hijau("C18:C21", "C18=0")
    s.bagian(23, "Isi workbook")
    for r, (a, b) in enumerate([
        ("Dasbor", "Ringkasan satu halaman: angka utama, grafik, dan yang perlu perhatian"), ("Laporan", "Laporan realisasi anggaran bulanan, siap cetak"),
        ("Anggaran", "Prompt 1: anggaran lengkap, batas, target tabungan, urutan utang"), ("Kebocoran", "Prompt 2: 10 kebocoran terbesar dan naskah menelepon"),
        ("Tagihan", "Prompt 3: kalender tagihan, geser tanggal, pengingat"), ("Tabungan", "Prompt 4: setoran per tujuan dan rencana bulan seret"),
        ("Utang", "Prompt 5: snowball vs avalanche dan jadwal"), ("CekBulanan", "Prompt 6: evaluasi dan skor bulanan"), ("Bersama", "Prompt 7: pembagian untuk dua orang")], 24):
        c = s.isi(f"A{r}", a)
        c.hyperlink = Hyperlink(ref=c.coordinate, location=f"'{a}'!A1", display=a)  # tanpa display, Google Sheets menampilkan "#gid=..."
        c.font = huruf(warna="0563C1", underline="single")
        s.isi(f"B{r}", b); s.ws[f"C{r}"].border = GARIS
    s.catatan("A34", "Sheet hitungan (Hitung_... dan Jadwal_...) disembunyikan. Untuk melihatnya: Google Sheets menu Lihat > Sheet tersembunyi; Excel klik kanan tab > Unhide.")
    s.catatan("A35", "Ide 7 prompt: @agentprompts.ai di Threads"); s.ws["A35"].hyperlink = "https://www.threads.com/@agentprompts.ai/post/DhUQqIVlmvS"
    s.catatan("A36", "Ini alat bantu hitung, bukan nasihat keuangan profesional.")


def buat(tujuan, contoh):
    wb = Workbook()
    Lembar.semua = []
    wb.remove(wb.active)
    petunjuk(wb, contoh)
    P = pengaturan(wb, contoh)
    assert P["rencana"] == "Pengaturan!$B$7"  # dirujuk Utang
    transaksi(wb, contoh); kamus(wb); anggaran(wb, P); kebocoran(wb, P)
    tagihan(wb, P, contoh); tabungan(wb, P, contoh); utang(wb, contoh); baris_cek = cek_bulanan(wb, P); hitung_bulanan(wb, P); bersama(wb, P, contoh)
    laporan(wb, P, baris_cek); dasbor(wb, P)
    urut = ["Petunjuk", "Dasbor", "Laporan", "Pengaturan", "Transaksi", "Kamus", "Anggaran", "Kebocoran", "Tagihan", "Tabungan", "Utang", "CekBulanan", "Bersama"]
    wb._sheets.sort(key=lambda w: urut.index(w.title) if w.title in urut else 99)
    for s in Lembar.semua:
        s.selesai()
    wb.active = 1 if contoh else 0
    wb.calculation.fullCalcOnLoad = True
    wb.save(tujuan)
    return tujuan


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
    folder.mkdir(parents=True, exist_ok=True)
    for nama, contoh in (("anggaran-rumah-contoh.xlsx", True), ("anggaran-rumah-kosong.xlsx", False)):
        print(buat(folder / nama, contoh))
