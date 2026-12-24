# Blueprint Arsitektur & Refactor Total: Aplikasi Web SPK MFEP (Next.js + FastAPI)

Dokumen ini menjadi panduan teknis lengkap untuk melakukan **refactor total** repositori Python lama (`santz1994/mfep`) menjadi aplikasi web modern berbasis **Next.js (React + TypeScript)** di sisi frontend dan **FastAPI (Python)** di sisi backend, dengan logika perhitungan yang difokuskan **100% pada metode MFEP (Multi-Factor Evaluation Process)** studi kasus Pemilihan Kafe Terbaik di Purwakarta.

## 1. Tujuan Arsitektur & Ruang Lingkup

* **Mempertahankan Python sebagai mesin hitung (Backend):** Seluruh perhitungan MFEP, validasi bobot, dan pembuatan ekspor Excel tetap berada di Python agar akurat, mudah diuji, dan langsung sinkron dengan file `SPK_MFEP_Kafe_Purwakarta.xlsx` serta artikel jurnal.
* **Memodernisasi antarmuka (Frontend):** Mengganti GUI desktop Tkinter dengan aplikasi web responsif berbasis Next.js + Tailwind CSS agar mudah didemokan di browser, responsif saat mengubah nilai, dan rapi untuk dokumentasi laporan/presentasi.
* **Fokus murni MFEP:** Menghapus sisa normalisasi metode SAW dan menghindari fitur di luar inti MFEP. Alur aplikasi dibatasi pada penentuan bobot faktor ($W$), penilaian 19 subkriteria ($E$), perhitungan $WE = W \times E$, $TWE = \sum WE$, peringkat, dan ekspor hasil.

## 2. Audit & Rencana Refactor Total dari Repositori Lama

Berikut pemetaan masalah pada repositori `santz1994/mfep` saat ini beserta perubahan yang dilakukan pada arsitektur baru:

| Komponen Lama (`santz1994/mfep`) | Masalah yang Ditemukan | Hasil Refactor Total (Next.js + FastAPI) |
|---|---|---|
| `mfep.py` (`hitung_mfep`) | Mencampur normalisasi SAW (`v / max` dan `min / v`) sehingga skor keluar pada skala 0–1. | Dirombak menjadi `backend/app/services/mfep_engine.py` dengan rumus **MFEP murni**: $E_{ij} = \text{rata-rata subkriteria}$, $WE_{ij} = W_j \times E_{ij}$, $TWE_i = \sum WE_{ij}$ (skala 1–5). |
| `mfep.py` (`data_contoh`) | Data bawaan masih pemilihan laptop (5 kriteria datar tanpa subkriteria). | Dipindahkan ke `backend/app/data/preset_kafe.py` berisi **5 kafe Purwakarta**, **5 kriteria utama**, **19 subkriteria**, dan **standar parameter nilai 1–5**. |
| `app.py` (Tkinter, hilang dari commit) | Hanya tersisa bytecode `.pyc` di `__pycache__/`; tampilan desktop kaku. | Diganti total oleh aplikasi web `frontend/` berbasis **Next.js App Router + Tailwind CSS + Recharts**. |
| `__pycache__/` ikut ter-commit | Mengotori repositori Git dengan berkas biner sementara. | Dihapus dari Git tracking dan ditambahkan `.gitignore` standar Python + Node.js. |
| `README.md` | Menuliskan rumus normalisasi SAW sebagai rumus MFEP. | Diperbarui agar mendokumentasikan rumus MFEP murni, struktur monorepo, dan cara menjalankan backend & frontend. |

## 3. Struktur Direktori Proyek (Monorepo)

Simpan backend dan frontend dalam satu repositori Git agar mudah dikelola dan disinkronkan:

```text
mfep/
├── .gitignore
├── README.md
├── docs/
│   └── SPK_MFEP_Kafe_Purwakarta.xlsx
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   ├── app/
│   │   ├── main.py                  # Entrypoint FastAPI + konfigurasi CORS
│   │   ├── schemas/
│   │   │   └── mfep_schema.py       # Model validasi Pydantic v2
│   │   ├── services/
│   │   │   ├── mfep_engine.py       # Mesin hitung MFEP murni (refactor dari mfep.py)
│   │   │   └── excel_exporter.py    # Generator file .xlsx hasil MFEP (openpyxl)
│   │   ├── routers/
│   │   │   └── mfep_router.py       # Endpoint REST API /api/mfep/*
│   │   └── data/
│   │       └── preset_kafe.py       # Data awal 5 kafe, 5 kriteria, 19 subkriteria & rubrik 1-5
│   └── tests/
│       └── test_mfep_engine.py      # Unit test verifikasi angka terhadap Excel & jurnal
└── frontend/
    ├── package.json
    ├── next.config.ts
    ├── tailwind.config.ts
    ├── .env.local.example
    └── src/
        ├── app/
        │   ├── layout.tsx
        │   └── page.tsx             # Halaman utama aplikasi SPK MFEP (3 tab terstruktur)
        ├── components/
        │   ├── WeightEditor.tsx     # Input bobot W1-W5 + validasi real-time ΣW = 1,00
        │   ├── SubcriteriaMatrix.tsx# Matriks input 19 subkriteria (skala 1-5) + rata-rata E
        │   ├── ParameterModal.tsx   # Referensi standar parameter pemberian nilai 1-5
        │   ├── MfepResultTable.tsx  # Matriks E, WE, TWE, Peringkat, & Status Rekomendasi
        │   └── TweBarChart.tsx      # Grafik batang perbandingan skor akhir TWE
        ├── lib/
        │   └── api.ts               # Client HTTP (fetch) ke FastAPI
        └── types/
            └── mfep.ts              # Definisi tipe TypeScript sinkron dengan Pydantic
```

## 4. Desain Backend — FastAPI (Python)

### 4.1 Model Data & Validasi (Pydantic v2)

Validasi ketat diterapkan langsung pada lapisan schema (`backend/app/schemas/mfep_schema.py`):

* **Kriteria (`CriterionInput`):** `code` (`C1`–`C5`), `name`, `weight` (float $0 < W \le 1$), dan daftar `subcriteria` (`code`, `name`, `direction`: `"benefit"` atau `"inversi"`).
* **Validasi Total Bobot:** Validator model memastikan $\left|\sum W_j - 1.0\right| \le 10^{-4}$; jika tidak sama dengan `1.00`, API mengembalikan HTTP `422 Unprocessable Entity` dengan pesan error yang jelas.
* **Alternatif (`AlternativeInput`):** `code` (`A1`–`A5`), `name`, dan `scores` (mapping `kode_subkriteria -> int` dengan batas ketat `1 <= skor <= 5`).

### 4.2 Spesifikasi REST API Endpoints

| Method | Endpoint | Fungsi | Output Utama |
|---|---|---|---|
| `GET` | `/api/health` | Cek status server FastAPI | `{"status": "ok"}` |
| `GET` | `/api/mfep/preset` | Memuat data default studi kasus Kafe Purwakarta | 5 kriteria, bobot default, 19 subkriteria, 5 kafe, dan rubrik nilai 1–5 |
| `POST` | `/api/mfep/calculate` | Menjalankan perhitungan MFEP murni | Matriks `E`, `WE`, `TWE`, `rank`, `status`, dan `total_weight` |
| `POST` | `/api/mfep/export/xlsx` | Mengekspor hasil aktif ke file Excel `.xlsx` | Stream file `SPK_MFEP_Hasil.xlsx` (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`) |

### 4.3 Logika Inti `mfep_engine.py` (MFEP Murni)

Urutan eksekusi di dalam `calculate_mfep(payload)` harus persis mengikuti rumus baku MFEP tanpa normalisasi SAW:

1. **Verifikasi bobot:** Pastikan seluruh kriteria memiliki bobot positif dan $\sum_{j=1}^{m} W_j = 1,00$.
2. **Hitung Nilai Evaluasi Faktor ($E_{ij}$):** Untuk setiap alternatif $i$ dan kriteria utama $j$, hitung rata-rata aritmetika dari seluruh subkriteria milik kriteria $j$:
   $$E_{ij} = \frac{1}{k_j} \sum_{t=1}^{k_j} e_{ijt}$$
   *(Catatan: subkriteria bertipe biaya seperti kecepatan pelayanan, keterjangkauan harga, dan jarak dari Royal Campaka sudah dibalik arah skalanya pada tahap pemberian skor 1–5 sehingga seluruh $e_{ijt}$ searah benefit).*
3. **Hitung Weighted Evaluation ($WE_{ij}$):**
   $$WE_{ij} = W_j \times E_{ij}$$
4. **Hitung Total Weighted Evaluation ($TWE_i$):**
   $$TWE_i = \sum_{j=1}^{m} WE_{ij}$$
5. **Pemeringkatan:** Urutkan alternatif berdasarkan $TWE_i$ tertinggi ke terendah (`rank = 1` adalah Rekomendasi Terbaik; jika ada nilai identik, gunakan peringkat standar/competition ranking seperti fungsi `RANK` di Excel).

### 4.4 Contoh Kontrak JSON (`POST /api/mfep/calculate`)

**Contoh Request (ringkas):**

```json
{
  "criteria": [
    { "code": "C1", "name": "Rasa dan Kualitas Menu", "weight": 0.25, "subcriteria": ["C1.1", "C1.2", "C1.3", "C1.4"] },
    { "code": "C2", "name": "Pelayanan", "weight": 0.20, "subcriteria": ["C2.1", "C2.2", "C2.3", "C2.4"] },
    { "code": "C3", "name": "Suasana, Kebersihan & Fasilitas", "weight": 0.25, "subcriteria": ["C3.1", "C3.2", "C3.3", "C3.4"] },
    { "code": "C4", "name": "Harga dan Nilai", "weight": 0.15, "subcriteria": ["C4.1", "C4.2", "C4.3", "C4.4"] },
    { "code": "C5", "name": "Aksesibilitas Lokasi", "weight": 0.15, "subcriteria": ["C5.1", "C5.2", "C5.3"] }
  ],
  "alternatives": [
    {
      "code": "A2",
      "name": "Koufee Coffee Shop",
      "scores": {
        "C1.1": 5, "C1.2": 5, "C1.3": 5, "C1.4": 4,
        "C2.1": 5, "C2.2": 5, "C2.3": 5, "C2.4": 4,
        "C3.1": 5, "C3.2": 5, "C3.3": 5, "C3.4": 5,
        "C4.1": 4, "C4.2": 5, "C4.3": 4, "C4.4": 4,
        "C5.1": 4, "C5.2": 3, "C5.3": 5
      }
    }
  ]
}
```

**Contoh Response (hasil presisi sinkron Excel & jurnal):**

```json
{
  "total_weight": 1.0,
  "results": [
    {
      "code": "A2",
      "name": "Koufee Coffee Shop",
      "factor_evaluation": { "C1": 4.75, "C2": 4.75, "C3": 5.0, "C4": 4.25, "C5": 4.0 },
      "weighted_evaluation": { "C1": 1.1875, "C2": 0.95, "C3": 1.25, "C4": 0.6375, "C5": 0.6 },
      "twe": 4.625,
      "rank": 1,
      "status": "Rekomendasi Terbaik"
    }
  ]
}
```

### 4.5 Unit Test Wajib (`backend/tests/test_mfep_engine.py`)

Buat pengujian otomatis dengan `pytest` menggunakan data preset 5 kafe Purwakarta untuk memastikan hasil engine tidak pernah meleset dari Excel dan artikel jurnal:

| Kode | Alternatif Kafe | Target TWE Presisi | Target Tampilan (2 Desimal) | Target Peringkat |
|---|---|---|---|---|
| `A2` | Koufee Coffee Shop | `4.6250` | `4.63` | 1 |
| `A3` | Two Elements Coffee & Kitchen | `4.2000` | `4.20` | 2 |
| `A5` | Pendopo Coffee | `4.1750` | `4.18` | 3 |
| `A4` | Stasiun Kopi Purwakarta | `3.9125` | `3.91` | 4 |
| `A1` | Hutan Jati Cafe & Gelato | `3.4750` | `3.48` | 5 |

## 5. Desain Frontend — Next.js (React + TypeScript)

### 5.1 Alur Antarmuka (3 Bagian Utama, Fokus MFEP)

1. **Tab 1 — Bobot Kriteria ($W$):**
   * Menampilkan 5 kriteria utama (`C1`–`C5`) lengkap dengan input bobot desimal (atau input skor kepentingan yang dinormalisasi otomatis).
   * Menampilkan indikator status validasi langsung: hijau bila $\sum W = 1,00$, merah bila kurang/lebih dari `1,00` (tombol Hitung dinonaktifkan hingga valid).
2. **Tab 2 — Penilaian 19 Subkriteria ($E$):**
   * Tabel interaktif per kelompok kriteria (`C1.1`–`C5.3`) dengan dropdown/input cepat angka `1` sampai `5` untuk tiap kafe.
   * Mendukung **Tambah / Hapus Alternatif Kafe** dan tombol **Reset ke Data Kafe Purwakarta**.
   * Baris subtotal per kriteria menampilkan nilai rata-rata $E$ secara otomatis di layar.
   * Tombol **Lihat Standar Parameter 1–5** membuka modal referensi rubrik penilaian agar pengguna tahu alasan objektif di balik skor 1 sampai 5.
3. **Tab 3 — Hasil Perhitungan MFEP:**
   * Menampilkan kartu ringkas pemenang peringkat 1 (nama kafe + skor TWE).
   * Tabel matriks lengkap bergaya Excel MFEP: kolom `E` dan `WE` untuk `C1`–`C5`, kolom `TWE`, `Peringkat`, dan badge `Status`.
   * Satu grafik batang horizontal (`Recharts`) untuk membandingkan skor akhir `TWE` (skala sumbu 0–5).
   * Tombol **Unduh Excel (.xlsx)** yang memanggil `POST /api/mfep/export/xlsx`.

### 5.2 Integrasi Frontend ↔ Backend

* Simpan alamat backend di `frontend/.env.local` sebagai `NEXT_PUBLIC_API_URL=http://localhost:8000`.
* Aktifkan `CORSMiddleware` di `backend/app/main.py` agar mengizinkan origin frontend lokal (`http://localhost:3000`) dan domain produksi (misalnya `https://<proyek>.vercel.app`).
* Pisahkan seluruh pemanggilan API ke `frontend/src/lib/api.ts` agar komponen React tetap bersih dan mudah dirawat.

## 6. Dependensi, Git Hygiene, & Cara Menjalankan

### 6.1 Dependensi Minimal

* **Backend (`backend/requirements.txt`):** `fastapi`, `uvicorn[standard]`, `pydantic`, `openpyxl`, `pytest`, `httpx`.
* **Frontend (`frontend/package.json`):** `next`, `react`, `react-dom`, `typescript`, `tailwindcss`, `lucide-react`, `recharts`.

### 6.2 File `.gitignore` Wajib

Tambahkan `.gitignore` di root repositori agar file sementara tidak lagi ter-commit seperti sebelumnya:

```gitignore
# Python
__pycache__/
*.py[cod]
.venv/
venv/
.pytest_cache/

# Node / Next.js
frontend/node_modules/
frontend/.next/
frontend/out/

# Environment & OS
.env
.env.local
.DS_Store
```

### 6.3 Menjalankan di Lokal (Development)

```bash
# Terminal 1 — Jalankan Backend FastAPI
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Jalankan Frontend Next.js
cd frontend
npm install
npm run dev
```

### 6.4 Opsi Deployment Produksi

| Lapisan | Platform Disarankan | Konfigurasi Kunci |
|---|---|---|
| **Backend (FastAPI)** | Render / Railway | Root directory: `backend`, Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| **Frontend (Next.js)** | Vercel | Root directory: `frontend`, Env variable: `NEXT_PUBLIC_API_URL=https://<url-backend>` |

## 7. Roadmap Eksekusi Refactor (4 Tahap)

1. **Tahap 1 — Bersihkan Repo & Refactor Engine Python:** Hapus `__pycache__/`, buat `.gitignore`, rombak `mfep.py` menjadi `mfep_engine.py` murni MFEP, masukkan data preset 5 kafe Purwakarta, dan pastikan seluruh `pytest` lulus dengan skor TWE identik Excel (`4.6250`, `4.2000`, `4.1750`, `3.9125`, `3.4750`).
2. **Tahap 2 — Bangun API FastAPI & Ekspor Excel:** Implementasikan endpoint `/api/mfep/preset`, `/api/mfep/calculate`, dan `/api/mfep/export/xlsx`, lalu uji melalui Swagger UI (`/docs`).
3. **Tahap 3 — Bangun Antarmuka Next.js:** Implementasikan 3 tab utama (Bobot, Penilaian 19 Subkriteria + Modal Parameter 1–5, dan Hasil MFEP + Grafik TWE) yang terhubung ke FastAPI.
4. **Tahap 4 — Sinkronisasi Dokumentasi & Deploy:** Perbarui `README.md` sesuai rumus MFEP murni, lakukan uji end-to-end (ubah skor -> hitung -> unduh Excel), lalu deploy ke Render/Railway dan Vercel.
