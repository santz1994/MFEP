"""Inti perhitungan SPK metode MFEP (Multi-Factor Evaluation Process).

Alur:
1. Nilai mentah alternatif dikonversi menjadi skor penilaian lewat SKALA
   (contoh: RAM 4 GB = skor 2, 8 GB = skor 3, 16 GB = skor 4).
2. Skor ternormalisasi per kriteria (semakin tinggi skor semakin baik).
3. Pembobotan: bobot ternormalisasi x skor ternormalisasi.
4. Skor akhir dijumlahkan lalu diurutkan menurun.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

BENEFIT = "benefit"
COST = "cost"
TIPE_KRITERIA = (BENEFIT, COST)

INF = float("inf")
NINF = float("-inf")


# --------------------------------------------------------------------- format


def format_rupiah(nilai: float) -> str:
    tanda = "-" if nilai < 0 else ""
    return tanda + "Rp" + f"{abs(nilai):,.0f}".replace(",", ".")


def format_nilai(nilai: float, satuan: str = "") -> str:
    if satuan == "Rp":
        return format_rupiah(nilai)
    if nilai in (INF, NINF):
        return "∞"
    angka = f"{nilai:g}".replace(".", ",")
    return f"{angka} {satuan}".strip() if satuan else angka


def parse_angka(teks: str) -> float:
    """Mengubah teks angka (Rupiah/format Indonesia) menjadi float."""
    bersih = "".join(c for c in str(teks).strip() if c.isdigit() or c in ".,-")
    if not bersih or bersih.strip("-.,") == "":
        raise ValueError(f"'{teks}' bukan angka yang valid.")
    koma, titik = bersih.count(","), bersih.count(".")
    if koma and titik:
        if bersih.rfind(",") > bersih.rfind("."):
            bersih = bersih.replace(".", "").replace(",", ".")
        else:
            bersih = bersih.replace(",", "")
    elif koma or titik:
        simbol = "," if koma else "."
        jumlah = koma or titik
        digit_setelah = len(bersih) - bersih.rfind(simbol) - 1
        if jumlah == 1 and digit_setelah != 3:
            bersih = bersih.replace(simbol, ".")
        else:
            bersih = bersih.replace(simbol, "")
    try:
        return float(bersih)
    except ValueError:
        raise ValueError(f"'{teks}' bukan angka yang valid.")


def parse_batas(teks: str, arah: str) -> float:
    """Membaca batas skala; kosong/inf berarti tak hingga."""
    bersih = str(teks).strip().lower()
    if bersih in ("", "inf", "∞", "-", "tak hingga"):
        return INF if arah == "atas" else NINF
    return parse_angka(teks)


# --------------------------------------------------------------------- model


@dataclass
class Skala:
    """Satu tingkat penilaian: rentang nilai mentah -> skor."""

    label: str
    batas_bawah: float
    batas_atas: float
    skor: float

    def cocok(self, nilai: float) -> bool:
        return self.batas_bawah < nilai <= self.batas_atas

    def rentang_teks(self, satuan: str = "") -> str:
        b, a = self.batas_bawah, self.batas_atas
        if b == NINF and a == INF:
            return "semua nilai"
        if b == NINF:
            return f"≤ {format_nilai(a, satuan)}"
        if a == INF:
            return f"> {format_nilai(b, satuan)}"
        return f"{format_nilai(b, satuan)} – {format_nilai(a, satuan)}"


@dataclass
class Kriteria:
    nama: str
    bobot: float
    tipe: str = BENEFIT
    satuan: str = ""
    skala: List[Skala] = field(default_factory=list)


@dataclass
class Alternatif:
    nama: str
    nilai: List[float]


@dataclass
class Hasil:
    nama: str
    skor: float
    skor_kriteria: List[float]
    label_tingkat: List[str]
    normalisasi: List[float]
    terbobot: List[float]
    peringkat: int = 0


# ----------------------------------------------------------------- perhitungan


def cari_skala(k: Kriteria, nilai: float) -> Optional[Skala]:
    for s in k.skala:
        if s.cocok(nilai):
            return s
    return None


def _validasi_skala(k: Kriteria) -> None:
    urut = sorted(k.skala, key=lambda s: s.batas_bawah)
    for s in urut:
        if not s.label.strip():
            raise ValueError(f"Ada tingkat skala tanpa nama pada kriteria '{k.nama}'.")
        if s.batas_bawah >= s.batas_atas:
            raise ValueError(
                f"Rentang tingkat '{s.label}' pada kriteria '{k.nama}' tidak valid."
            )
        if s.skor < 0:
            raise ValueError(f"Skor tingkat '{s.label}' tidak boleh negatif.")
    for s1, s2 in zip(urut, urut[1:]):
        if s2.batas_bawah < s1.batas_atas:
            raise ValueError(
                f"Rentang tingkat '{s1.label}' dan '{s2.label}' pada kriteria "
                f"'{k.nama}' saling tumpang tindih."
            )
        if k.tipe == BENEFIT and s2.skor < s1.skor:
            raise ValueError(
                f"Skor kriteria '{k.nama}' (benefit) harus naik: tingkat "
                f"'{s1.label}' tidak boleh lebih tinggi skornya dari '{s2.label}'."
            )
        if k.tipe == COST and s2.skor > s1.skor:
            raise ValueError(
                f"Skor kriteria '{k.nama}' (cost) harus turun: tingkat "
                f"'{s1.label}' tidak boleh lebih rendah skornya dari '{s2.label}'."
            )


def hitung_mfep(
    kriteria: Sequence[Kriteria], alternatif: Sequence[Alternatif]
) -> List[Hasil]:
    if not kriteria:
        raise ValueError("Minimal harus ada satu kriteria.")
    if not alternatif:
        raise ValueError("Minimal harus ada satu alternatif.")

    n = len(kriteria)
    for k in kriteria:
        if k.tipe not in TIPE_KRITERIA:
            raise ValueError(f"Tipe kriteria '{k.nama}' tidak dikenal: {k.tipe}.")
        if k.bobot < 0:
            raise ValueError(f"Bobot kriteria '{k.nama}' tidak boleh negatif.")
        if k.skala:
            _validasi_skala(k)
    for a in alternatif:
        if len(a.nilai) != n:
            raise ValueError(
                f"Jumlah nilai alternatif '{a.nama}' adalah {len(a.nilai)}, "
                f"seharusnya {n} (sesuai jumlah kriteria)."
            )

    total_bobot = sum(k.bobot for k in kriteria)
    if total_bobot <= 0:
        raise ValueError("Total bobot kriteria harus lebih dari nol.")
    bobot = [k.bobot / total_bobot for k in kriteria]

    # nilai mentah -> skor penilaian
    matriks: List[List[float]] = []
    matriks_label: List[List[str]] = []
    for a in alternatif:
        baris, label_baris = [], []
        for j, k in enumerate(kriteria):
            nilai = a.nilai[j]
            if k.skala:
                s = cari_skala(k, nilai)
                if s is None:
                    raise ValueError(
                        f"Nilai {format_nilai(nilai, k.satuan)} pada kriteria "
                        f"'{k.nama}' (alternatif '{a.nama}') tidak masuk skala "
                        "penilaian mana pun. Perluas rentang skala."
                    )
                baris.append(s.skor)
                label_baris.append(s.label)
            else:
                baris.append(nilai)
                label_baris.append("nilai mentah")
        matriks.append(baris)
        matriks_label.append(label_baris)

    normalisasi_per_kolom: List[List[float]] = []
    for j, k in enumerate(kriteria):
        kolom = [m[j] for m in matriks]
        if k.skala or k.tipe == BENEFIT:
            acuan = max(kolom)
            if acuan <= 0:
                raise ValueError(
                    f"Nilai kriteria '{k.nama}' harus memiliki nilai/skor "
                    "maksimum lebih dari nol."
                )
            normalisasi_per_kolom.append([v / acuan for v in kolom])
        else:
            if any(v <= 0 for v in kolom):
                raise ValueError(
                    f"Nilai kriteria '{k.nama}' (cost) harus lebih dari nol."
                )
            acuan = min(kolom)
            normalisasi_per_kolom.append([acuan / v for v in kolom])

    hasil: List[Hasil] = []
    for i, a in enumerate(alternatif):
        norm = [normalisasi_per_kolom[j][i] for j in range(n)]
        terbobot = [bobot[j] * norm[j] for j in range(n)]
        hasil.append(
            Hasil(
                nama=a.nama,
                skor=sum(terbobot),
                skor_kriteria=list(matriks[i]),
                label_tingkat=list(matriks_label[i]),
                normalisasi=norm,
                terbobot=terbobot,
            )
        )

    hasil.sort(key=lambda h: h.skor, reverse=True)
    sebelum = None
    peringkat_aktual = 0
    for posisi, h in enumerate(hasil, start=1):
        if sebelum is None or abs(h.skor - sebelum) > 1e-12:
            peringkat_aktual = posisi
            sebelum = h.skor
        h.peringkat = peringkat_aktual
    return hasil


def data_contoh() -> Tuple[List[Kriteria], List[Alternatif]]:
    """Data contoh: pemilihan laptop terbaik, lengkap dengan skala penilaian."""
    kriteria = [
        Kriteria(
            "Harga", 30, COST, "Rp",
            [
                Skala("Sangat Murah", NINF, 7_500_000, 5),
                Skala("Murah", 7_500_000, 9_000_000, 4),
                Skala("Sedang", 9_000_000, 10_500_000, 3),
                Skala("Mahal", 10_500_000, 12_000_000, 2),
                Skala("Sangat Mahal", 12_000_000, INF, 1),
            ],
        ),
        Kriteria(
            "RAM (GB)", 20, BENEFIT, "GB",
            [
                Skala("Kurang", NINF, 4, 2),
                Skala("Cukup", 4, 8, 3),
                Skala("Baik", 8, 16, 4),
                Skala("Sangat Baik", 16, INF, 5),
            ],
        ),
        Kriteria(
            "Penyimpanan (GB)", 15, BENEFIT, "GB",
            [
                Skala("Kurang", NINF, 256, 2),
                Skala("Cukup", 256, 512, 3),
                Skala("Baik", 512, 1024, 4),
                Skala("Sangat Baik", 1024, INF, 5),
            ],
        ),
        Kriteria(
            "Kecepatan Prosesor (GHz)", 15, BENEFIT, "GHz",
            [
                Skala("Kurang", NINF, 2.5, 2),
                Skala("Cukup", 2.5, 3.0, 3),
                Skala("Baik", 3.0, 3.5, 4),
                Skala("Sangat Baik", 3.5, INF, 5),
            ],
        ),
        Kriteria(
            "Baterai (jam)", 20, BENEFIT, "jam",
            [
                Skala("Kurang", NINF, 6, 2),
                Skala("Cukup", 6, 8, 3),
                Skala("Baik", 8, 10, 4),
                Skala("Sangat Baik", 10, INF, 5),
            ],
        ),
    ]
    alternatif = [
        Alternatif("Laptop A", [9_500_000, 16, 512, 3.2, 8]),
        Alternatif("Laptop B", [12_000_000, 32, 1024, 4.1, 10]),
        Alternatif("Laptop C", [7_500_000, 8, 256, 2.8, 6]),
        Alternatif("Laptop D", [10_500_000, 16, 512, 3.6, 12]),
        Alternatif("Laptop E", [8_000_000, 16, 256, 3.0, 9]),
    ]
    return kriteria, alternatif
