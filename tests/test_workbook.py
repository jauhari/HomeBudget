"""Membangun workbook, menghitungnya dengan LibreOffice, lalu mencocokkan dengan hitungan Python yang terpisah."""
import datetime as dt
import math
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import buat_anggaran as B
import data_contoh as D

pytestmark = pytest.mark.skipif(not shutil.which("soffice"), reason="butuh LibreOffice")
SIFAT = {k: s for k, s in D.KATEGORI if k}
KONSUMSI = ("Tetap", "Kebutuhan", "Keinginan", "Tak Terduga")


def hitung(tmp, contoh=True, ubah=None):
    asal = tmp / "asal.xlsx"
    B.buat(asal, contoh)
    if ubah:
        wb = openpyxl.load_workbook(asal)
        ubah(wb)
        wb.save(asal)
    subprocess.run(["soffice", f"-env:UserInstallation=file://{tmp}/profil", "--headless", "--convert-to", "xlsx",
                    "--outdir", str(tmp / "hasil"), str(asal)], check=True, capture_output=True, timeout=300)
    return openpyxl.load_workbook(tmp / "hasil" / "asal.xlsx", data_only=True)


@pytest.fixture(scope="module")
def wb(tmp_path_factory):
    return hitung(tmp_path_factory.mktemp("contoh"))


@pytest.fixture(scope="module")
def kosong(tmp_path_factory):
    return hitung(tmp_path_factory.mktemp("kosong"), contoh=False)


def cari_kamus(ket):
    cocok = [(len(k[0]), -i, k) for i, k in enumerate(D.KAMUS) if k[0] in ket.upper()]
    return max(cocok)[2] if cocok else None


def rekap():
    kat, toko = defaultdict(int), defaultdict(int)
    for tgl, ket, keluar, masuk in D.transaksi():
        _, t, k, _ = cari_kamus(ket)
        v = (keluar or 0) - (masuk or 0)
        kat[k, tgl.month] += -v if SIFAT[k] == "Pemasukan" else v
        toko[t, tgl.month] += v
    return kat, toko


def tabel(ws, r1, r2, kunci="A"):
    return {ws[f"{kunci}{r}"].value: r for r in range(r1, r2 + 1) if ws[f"{kunci}{r}"].value}


def galat(wb):
    return [f"{ws.title}!{c.coordinate}={c.value}" for ws in wb for row in ws.iter_rows() for c in row
            if isinstance(c.value, str) and c.value.startswith("#") and c.value[1:2].isupper()]


def test_tanpa_galat(wb, kosong):
    assert galat(wb) == [] and galat(kosong) == []
    for w in (wb, kosong):
        assert [w["Petunjuk"][f"C{r}"].value for r in range(18, 22)] == [0, 0, 0, 0]


def test_kategori_tiap_transaksi(wb):
    for r, (_, ket, *_) in enumerate(D.transaksi(), B.TX1):
        _, toko, kat, _ = cari_kamus(ket)
        assert (wb["Transaksi"][f"F{r}"].value, wb["Transaksi"][f"H{r}"].value) == (kat, toko), ket
    assert cari_kamus("GRABFOOD")[1] == "GrabFood"


def test_anggaran(wb):
    ws, (kat, _) = wb["Anggaran"], rekap()
    baris = tabel(ws, B.KT1, B.KT2)
    batas = {}
    for k, r in baris.items():
        bulan = [kat[k, m] for m in (8, 9, 10)]
        assert [ws[f"{c}{r}"].value for c in "CDE"] == bulan, k
        rata = sum(bulan) / 3
        pot = {"Tetap": 0, "Kebutuhan": .05, "Keinginan": .2}.get(SIFAT[k])
        if pot is not None:
            assert ws[f"I{r}"].value == math.ceil(round(rata * (1 - pot) / 1e4, 6)) * 10_000, k
        batas[k] = ws[f"I{r}"].value
    luar = sum(v for k, v in batas.items() if SIFAT[k] in KONSUMSI)
    utang = sum(u[3] for u in D.UTANG) + D.UTANG_EKSTRA
    assert (ws["B4"].value, ws["B5"].value, ws["B6"].value) == (15_000_000, luar, utang)
    assert ws["B8"].value == 15_000_000 - luar - utang - batas["Tabungan"] >= 0


def test_kebocoran(wb):
    ws, (kat, toko) = wb["Kebocoran"], rekap()
    baris = tabel(ws, 11, 20, "B")
    biaya = [ws[f"I{r}"].value for r in range(11, 21)]
    assert biaya == sorted(biaya, reverse=True)
    for t, r in baris.items():
        m = [toko[t, x] for x in (9, 10, 11)]
        assert [ws[f"{c}{r}"].value for c in "EFG"] == m
        if ws[f"C{r}"].value == "Naik":
            k = ws[f"D{r}"].value
            naik = min(m[2] - sum(m[:2]) / 2, kat[k, 11] - (kat[k, 9] + kat[k, 10]) / 2)
            assert ws[f"I{r}"].value == pytest.approx(naik * 12)
        else:
            assert ws[f"I{r}"].value == pytest.approx(sum(m) * 4)
    langganan = {k[1] for k in D.KAMUS if k[3] in ("Langganan", "Biaya") and toko[k[1], 11]}
    assert langganan <= set(baris) and {"GoFood", "Kopi Kenangan"} <= set(baris)
    assert not {"Alfamart", "Indomaret"} & set(baris)
    assert (ws["B26"].value, ws["B33"].value) == ("IndiHome", "Telkomsel")


def test_tagihan(wb):
    ws = wb["Tagihan"]
    a = wb["Anggaran"]
    harian = sum(a[f"I{r}"].value for r in range(B.KT1, B.KT2 + 1) if a[f"B{r}"].value in ("Kebutuhan", "Keinginan", "Tak Terduga")) / 31
    saldo, terendah = D.SALDO_AWAL, D.SALDO_AWAL
    for h in range(1, 32):
        saldo += sum(p[1] for p in D.PEMASUKAN if p[2] == h) - sum(t[1] for t in D.TAGIHAN if t[2] == h) - harian
        if h == 26:
            saldo -= wb["Tabungan"]["I20"].value + D.UTANG_EKSTRA
        terendah = min(terendah, saldo)
        assert ws[f"F{40+h}"].value == pytest.approx(saldo)
    butuh = D.SALDO_AWAL - terendah + .1 * sum(t[1] for t in D.TAGIHAN)
    assert ws["B8"].value == math.ceil(butuh / 1e4) * 10_000
    assert ws["G22"].value - ws["H22"].value == dt.timedelta(days=7)


def test_tabungan(wb):
    ws = wb["Tabungan"]
    sisa = ws["B8"].value
    for r in sorted((r for r in range(14, 20) if ws[f"F{r}"].value), key=lambda r: ws[f"F{r}"].value):
        assert ws[f"I{r}"].value == min(ws[f"H{r}"].value, sisa)
        sisa -= ws[f"I{r}"].value
    assert sisa >= 0 and [ws[f"F{r}"].value for r in (14, 15, 16)] == [1, 2, 3]


def simulasi(utang, ekstra, urut, gulir=True):
    s = {n: b for n, b, *_ in sorted(utang, key=urut)}
    info = {n: (r, m) for n, _, r, m in utang}
    total, bunga, lunas = sum(m for *_, m in utang) + ekstra, 0, {}
    for bulan in range(1, 241):
        b = {n: math.floor(v * info[n][0] / 12 + .5) for n, v in s.items()}
        bunga += sum(b.values())
        bayar = {n: min(info[n][1], s[n] + b[n]) for n in s}
        kolam = max(0, total - sum(bayar.values())) if gulir else 0
        for n in s:
            tambah = min(kolam, s[n] + b[n] - bayar[n])
            bayar[n] += tambah
            kolam -= tambah
            s[n] += b[n] - bayar[n]
            if s[n] == 0:
                lunas.setdefault(n, bulan)
        if not any(s.values()):
            break
    return bunga, bulan, lunas


def cek_utang(ws, utang, ekstra):
    r0 = 22
    for r, kol, urut, g in ((r0, "H", lambda u: u[1], True), (r0 + 1, "I", lambda u: -u[2], True), (r0 + 2, "J", lambda u: -u[2], False)):
        bunga, bulan, lunas = simulasi(utang, ekstra, urut, g)
        assert (ws[f"B{r}"].value, ws[f"C{r}"].value) == (bunga, bulan)
        for i, u in enumerate(utang):
            t = ws[f"{kol}{B.U1+i}"].value
            m = 11 + lunas[u[0]] - 1  # mulai Desember 2026
            assert (t.year, t.month) == (2026 + m // 12, m % 12 + 1)


def test_utang(wb):
    cek_utang(wb["Utang"], D.UTANG, D.UTANG_EKSTRA)
    assert wb["Utang"]["B7"].value == "Paylater > Kartu kredit > Cicilan motor"


def test_cek_bulanan(wb):
    ws, a, (kat, _) = wb["CekBulanan"], wb["Anggaran"], rekap()
    batas = {k: a[f"I{r}"].value for k, r in tabel(a, B.KT1, B.KT2).items()}
    kons = [k for k in batas if SIFAT[k] in KONSUMSI]
    baris = tabel(ws, 20, 41)
    for k, r in baris.items():
        assert (ws[f"C{r}"].value, ws[f"D{r}"].value) == (batas[k], kat[k, 11])
    keluar = sum(kat[k, 11] for k in kons)
    sesuai = sum(kat[k, 11] <= batas[k] * 1.05 for k in kons) / len(kons)
    skor = 40 * sesuai + 30 * min(1, kat["Tabungan", 11] / batas["Tabungan"]) + 20 * min(1, kat["Cicilan Utang", 11] / batas["Cicilan Utang"])
    skor += 10 * (15_000_000 >= keluar + kat["Tabungan", 11] + kat["Cicilan Utang", 11])
    assert (ws["B9"].value, ws["B10"].value, ws["G51"].value) == (15_000_000, keluar, round(skor))
    assert [ws[f"{k}51"].value for k in "BCDE"] == [15_000_000, keluar, kat["Tabungan", 11], kat["Cicilan Utang", 11]]
    assert ws["B7"].value.startswith("Makan di Luar lewat")


def test_laporan_dan_dasbor(wb):
    kat, _ = rekap()
    ws, cek = wb["Laporan"], wb["CekBulanan"]
    baris = tabel(ws, 5, 60, "B")
    for k in ("Gaji", "Makan di Luar", "Cicilan Utang", "Tabungan"):
        assert ws[f"D{baris[k]}"].value == kat[k, 11]
    keluar = sum(v for (k, m), v in kat.items() if m == 11 and SIFAT[k] in KONSUMSI)
    assert ws[f"D{baris['Jumlah pengeluaran']}"].value == keluar
    akhir = baris["SISA KAS BULAN INI"]
    assert (ws[f"C{akhir}"].value, ws[f"D{akhir}"].value) == (wb["Anggaran"]["B8"].value, cek["B15"].value)
    assert any(str(ws[f"A{r}"].value).startswith("Kontrol: cocok") for r in range(akhir, akhir + 6))

    ws = wb["Dasbor"]
    assert [ws[f"{k}5"].value for k in "ADGJM"] == [15_000_000, keluar, kat["Tabungan", 11], cek["B15"].value, cek["G51"].value]
    urut = sorted(((v, k) for (k, m), v in kat.items() if m == 11 and SIFAT[k] in KONSUMSI), reverse=True)[:8]
    assert [(ws[f"D{r}"].value, ws[f"A{r}"].value) for r in range(33, 41)] == urut
    for r, m in zip(range(52, 56), (8, 9, 10, 11)):
        assert ws[f"B{r}"].value == sum(v for (k, b), v in kat.items() if b == m and SIFAT[k] == "Pemasukan")
        assert ws[f"D{r}"].value == sum(v for (k, b), v in kat.items() if b == m and SIFAT[k] in KONSUMSI)


def test_bersama(wb):
    ws = wb["Bersama"]
    assert ws["B9"].value + ws["C9"].value == pytest.approx(ws["B11"].value + ws["C11"].value)
    assert ws["B6"].value == .6
    # patungan: total 3.450.000, Andi 60% = 2.070.000, sudah bayar 2.200.000
    assert ws["B58"].value.replace(".", ",") == "Budi transfer Rp130,000 ke Andi"


def test_kasus_tepi(tmp_path):
    """Cicilan di bawah bunga, bulan pendek, koreksi manual, kata kunci tak dikenal, tanggal teks, dan bulan seret."""
    def ubah(wb):
        t = wb["Transaksi"]
        n = B.TX1 + len(D.transaksi())
        t[f"A{n}"], t[f"B{n}"], t[f"C{n}"] = dt.date(2026, 11, 29), "TOKO ANEH", 77_000
        t[f"A{n+1}"], t[f"B{n+1}"], t[f"C{n+1}"] = "30-11-2026x", "NETFLIX", 1_000
        t[f"A{n+2}"], t[f"B{n+2}"], t[f"C{n+2}"], t[f"E{n+2}"] = dt.date(2026, 11, 30), "SHOPEE", 50_000, "Hiburan"
        t[f"A{n+3}"], t[f"B{n+3}"], t[f"C{n+3}"], t[f"E{n+3}"] = dt.date(2026, 10, 30), "SHOPEE", 1_000, "Salah Ketik"
        wb["Utang"][f"D{B.U1}"] = 100_000
        wb["Utang"]["B4"] = 0
        wb["Pengaturan"]["B7"] = dt.date(2027, 2, 1)
        wb["Tagihan"]["C32"] = 31
        wb["Tabungan"]["B9"] = 700_000
    w = hitung(tmp_path, ubah=ubah)
    assert galat(w) == []
    assert [w["Petunjuk"][f"C{r}"].value for r in (18, 19, 21)] == [1, 1, 1]
    assert w["CekBulanan"]["B14"].value == 77_000
    cek = tabel(w["CekBulanan"], 20, 41)
    assert w["CekBulanan"][f"D{cek['Hiburan']}"].value == rekap()[0]["Hiburan", 11] + 50_000
    u = w["Utang"]
    assert u["K12"].value.startswith("Cicilan minimum tidak menutup bunga")
    assert u["J12"].value == "> 20 tahun" and u["C24"].value == "> 240"
    assert u["C23"].value < 240  # digulirkan dari utang lain: tetap lunas
    assert w["Tagihan"]["G32"].value == dt.datetime(2027, 2, 28)
    assert w["Tagihan"]["C68"].value == 300_000
    tab = w["Tabungan"]
    assert tab["N20"].value == tab["I20"].value - 700_000 and tab["N14"].value == tab["I14"].value


def argumen(rumus, buka):
    """Argumen tingkat atas dari pemanggilan fungsi yang kurung bukanya di posisi `buka`."""
    out, dalam, kutip, awal = [], 0, False, buka + 1
    for i in range(buka, len(rumus)):
        c = rumus[i]
        if c == '"':
            kutip = not kutip
        elif not kutip:
            dalam += (c == "(") - (c == ")")
            if dalam == 0 or (c == "," and dalam == 1):
                out.append(rumus[awal:i])
                awal = i + 1
            if dalam == 0:
                return out


def test_kompatibel_google_sheets(tmp_path):
    """SUMIFS/COUNTIFS dengan rentang sebagai kriteria hanya jalan di Excel; dropdown tidak boleh diawali '='."""
    wb = openpyxl.load_workbook(B.buat(tmp_path / "x.xlsx", False))
    larik = re.compile(r"\$?[A-Z]+\$?\d+:\$?[A-Z]+\$?\d+")
    for ws in wb:
        for dv in ws.data_validations.dataValidation:
            assert not dv.formula1.startswith("=")
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    for m in re.finditer(r"(SUMIFS|COUNTIFS?|SUMIF)\(", c.value):
                        a = argumen(c.value, m.end() - 1)
                        kriteria = a[2::2] if m[1] == "SUMIFS" else a[1::2]
                        assert not any(larik.search(k) for k in kriteria), f"{ws.title}!{c.coordinate}"
    assert sum(dv.formula1 == B.KAT for ws in wb for dv in ws.data_validations.dataValidation) == 2


def test_kosong(kosong):
    assert kosong["Anggaran"]["B8"].value == 0
    assert kosong["Dasbor"]["A5"].value == 0 and kosong["Dasbor"]["A33"].value in (None, "")
    assert kosong["Transaksi"]["B6"].value is None
    assert kosong["CekBulanan"]["B5"].value == "Belum ada transaksi di bulan ini"
    assert kosong["Utang"]["A26"].value == "Tidak ada utang tercatat."
