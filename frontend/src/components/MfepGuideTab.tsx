"use client";

import React from "react";
import { BookOpen, Calculator, CheckCircle2, Info, Layers, Scale } from "lucide-react";
import { Criterion, MfepCalculationResponse } from "@/types/mfep";

interface MfepGuideTabProps {
  criteria: Criterion[];
  calculation: MfepCalculationResponse | null;
}

const SCALE_ITEMS = [
  {
    score: 1,
    label: "Sangat Kurang",
    badge: "bg-rose-100 text-rose-800 border-rose-200",
    desc: "Kinerja sangat buruk / jauh di bawah standar. Untuk indikator Inversi (biaya/jarak/waktu tunggu), berarti paling mahal, paling jauh, atau paling lama.",
  },
  {
    score: 2,
    label: "Kurang",
    badge: "bg-orange-100 text-orange-800 border-orange-200",
    desc: "Di bawah standar atau memiliki kekurangan yang cukup terasa bagi pengambil keputusan.",
  },
  {
    score: 3,
    label: "Cukup",
    badge: "bg-amber-100 text-amber-800 border-amber-200",
    desc: "Standar / rata-rata, layak dipertimbangkan namun belum menonjol dibanding alternatif lain.",
  },
  {
    score: 4,
    label: "Baik",
    badge: "bg-sky-100 text-sky-800 border-sky-200",
    desc: "Di atas rata-rata, memuaskan, dan memenuhi sebagian besar harapan pada indikator tersebut.",
  },
  {
    score: 5,
    label: "Sangat Baik",
    badge: "bg-emerald-100 text-emerald-800 border-emerald-200",
    desc: "Terbaik / ideal / unggul dibanding alternatif lain. Untuk indikator Inversi (cost), berarti paling murah, paling dekat, atau paling cepat.",
  },
];

export default function MfepGuideTab({
  criteria,
  calculation,
}: MfepGuideTabProps) {
  const sampleResult = calculation?.results[0] ?? null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">
          4. Panduan Skala Nilai (1–5) &amp; Cara Perhitungan MFEP
        </h2>
        <p className="text-sm text-slate-600">
          Penjelasan arti angka penilaian 1–5 (termasuk apa arti skor 4 atau 5) serta tahapan lengkap rumus{" "}
          <span className="font-semibold text-slate-900">
            Multi-Factor Evaluation Process (MFEP) murni
          </span>{" "}
          yang digunakan aplikasi ini.
        </p>
      </div>

      {/* Bagian 1: Arti Skala Nilai 1-5 */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2.5">
          <Scale className="h-5 w-5 text-brand-navy" />
          <h3 className="text-base font-semibold text-slate-900">
            A. Keterangan Skala Penilaian Evaluasi (1 sampai 5)
          </h3>
        </div>

        <div className="grid gap-3 md:grid-cols-5">
          {SCALE_ITEMS.map((item) => (
            <div
              key={item.score}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
            >
              <div>
                <div className="mb-2 flex items-center justify-between">
                  <span
                    className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border text-sm font-extrabold ${item.badge}`}
                  >
                    {item.score}
                  </span>
                  <span className="text-xs font-bold text-slate-800">
                    {item.label}
                  </span>
                </div>
                <p className="text-xs leading-relaxed text-slate-600">
                  {item.desc}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <div>
            <p className="font-semibold">
              Perbedaan Arah Indikator: Benefit vs Inversi (Cost)
            </p>
            <p className="mt-0.5 leading-relaxed">
              Pada <strong>Benefit</strong> (misal kualitas, kenyamanan, fasilitas), semakin tinggi kondisi nyatanya maka skornya semakin mendekati <strong>5</strong>. Pada <strong>Inversi / Cost</strong> (misal harga, jarak, waktu tunggu), arah skalanya dibalik saat pemberian skor sehingga <strong>semakin murah/dekat/cepat = skor 5</strong> dan <strong>semakin mahal/jauh/lama = skor 1</strong>. Karena semua skor sudah searah (5 selalu terbaik), MFEP tidak memerlukan normalisasi SAW.
            </p>
          </div>
        </div>
      </section>

      {/* Bagian 2: Tahapan & Rumus Perhitungan MFEP */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center gap-2.5">
          <Calculator className="h-5 w-5 text-brand-navy" />
          <h3 className="text-base font-semibold text-slate-900">
            B. Langkah &amp; Rumus Perhitungan MFEP Murni
          </h3>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="mb-1.5 flex items-center gap-2">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-brand-navy text-xs font-bold text-white">
                1
              </span>
              <h4 className="text-sm font-bold text-slate-900">
                Menentukan Bobot Kriteria Utama (W)
              </h4>
            </div>
            <p className="text-xs leading-relaxed text-slate-600">
              Tetapkan bobot kepentingan setiap kriteria utama (faktor) dalam bentuk desimal antara 0 dan 1 dengan syarat total seluruh bobot wajib tepat <strong>1.00</strong> (100%):
            </p>
            <div className="mt-2.5 rounded-lg bg-white px-3 py-2 font-mono text-xs font-semibold text-brand-navy ring-1 ring-slate-200">
              &Sigma; W_j = W_1 + W_2 + ... + W_m = 1.00
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="mb-1.5 flex items-center gap-2">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-brand-navy text-xs font-bold text-white">
                2
              </span>
              <h4 className="text-sm font-bold text-slate-900">
                Menghitung Nilai Evaluasi Faktor (E)
              </h4>
            </div>
            <p className="text-xs leading-relaxed text-slate-600">
              Setiap alternatif dinilai pada tiap subkriteria dengan skala 1–5. Nilai Evaluasi Faktor (<strong>E</strong>) untuk kriteria utama adalah rata-rata dari seluruh skor subkriterianya:
            </p>
            <div className="mt-2.5 rounded-lg bg-white px-3 py-2 font-mono text-xs font-semibold text-brand-navy ring-1 ring-slate-200">
              E_ij = (e_ij1 + e_ij2 + ... + e_ijk) / k_j
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="mb-1.5 flex items-center gap-2">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-brand-navy text-xs font-bold text-white">
                3
              </span>
              <h4 className="text-sm font-bold text-slate-900">
                Menghitung Weighted Evaluation (WE)
              </h4>
            </div>
            <p className="text-xs leading-relaxed text-slate-600">
              Kalikan bobot kriteria utama (<strong>W</strong>) dengan Nilai Evaluasi Faktor (<strong>E</strong>) secara langsung tanpa normalisasi min/max:
            </p>
            <div className="mt-2.5 rounded-lg bg-white px-3 py-2 font-mono text-xs font-semibold text-brand-navy ring-1 ring-slate-200">
              WE_ij = W_j &times; E_ij
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <div className="mb-1.5 flex items-center gap-2">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-brand-navy text-xs font-bold text-white">
                4
              </span>
              <h4 className="text-sm font-bold text-slate-900">
                Menghitung Total Weighted Evaluation (TWE) &amp; Peringkat
              </h4>
            </div>
            <p className="text-xs leading-relaxed text-slate-600">
              Jumlahkan seluruh nilai <strong>WE</strong> dari semua kriteria untuk tiap alternatif (rentang hasil 1.00–5.00). Alternatif dengan <strong>TWE tertinggi</strong> menjadi Peringkat 1 (Rekomendasi Terbaik):
            </p>
            <div className="mt-2.5 rounded-lg bg-white px-3 py-2 font-mono text-xs font-semibold text-brand-navy ring-1 ring-slate-200">
              TWE_i = &Sigma; WE_ij = WE_i1 + WE_i2 + ... + WE_im
            </div>
          </div>
        </div>
      </section>

      {/* Bagian 3: Contoh Perhitungan Langsung dari Data Aktif */}
      {sampleResult && criteria.length > 0 && (
        <section className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-5 shadow-sm">
          <div className="mb-3 flex items-center gap-2.5">
            <CheckCircle2 className="h-5 w-5 text-emerald-700" />
            <h3 className="text-base font-semibold text-emerald-950">
              C. Contoh Perhitungan Langsung (Peringkat #1 Saat Ini: {sampleResult.code} — {sampleResult.name})
            </h3>
          </div>

          <div className="overflow-x-auto rounded-lg border border-emerald-200 bg-white">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-emerald-700 text-white">
                <tr>
                  <th className="px-3 py-2 text-left font-semibold">Kriteria</th>
                  <th className="px-3 py-2 text-center font-semibold">Bobot (W)</th>
                  <th className="px-3 py-2 text-center font-semibold">Rata-rata Subkriteria (E)</th>
                  <th className="px-3 py-2 text-left font-semibold">Perhitungan WE = W &times; E</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {criteria.map((c) => {
                  const eVal = sampleResult.factor_evaluation[c.code] ?? 0;
                  const weVal = sampleResult.weighted_evaluation[c.code] ?? 0;
                  return (
                    <tr key={c.code}>
                      <td className="px-3 py-2 font-medium text-slate-900">
                        {c.code} — {c.name}
                      </td>
                      <td className="px-3 py-2 text-center font-mono">
                        {c.weight.toFixed(2)}
                      </td>
                      <td className="px-3 py-2 text-center font-mono">
                        {eVal.toFixed(4)}
                      </td>
                      <td className="px-3 py-2 font-mono text-slate-800">
                        {c.weight.toFixed(2)} &times; {eVal.toFixed(4)} ={" "}
                        <strong className="text-emerald-800">{weVal.toFixed(4)}</strong>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
              <tfoot className="bg-emerald-50 font-bold text-emerald-950">
                <tr>
                  <td colSpan={3} className="px-3 py-2.5 text-right">
                    Total Weighted Evaluation (TWE = &Sigma; WE):
                  </td>
                  <td className="px-3 py-2.5 font-mono text-sm">
                    {sampleResult.twe.toFixed(4)} (Rank #{sampleResult.rank} — {sampleResult.status})
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>
      )}

      {/* Bagian 4: Cara Mengubah Studi Kasus (Bukan Kafe) */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2.5">
          <Layers className="h-5 w-5 text-brand-navy" />
          <h3 className="text-base font-semibold text-slate-900">
            D. Cara Menggunakan Aplikasi untuk Studi Kasus Lain (Selain Kafe)
          </h3>
        </div>
        <ol className="list-decimal space-y-2 pl-5 text-xs leading-relaxed text-slate-700">
          <li>
            Buka <strong>Tab 1 (Bobot Kriteria)</strong>: ubah <strong>Judul Studi Kasus</strong> (misal: &ldquo;Pemilihan Laptop Terbaik&rdquo;, &ldquo;Pemilihan Supplier&rdquo;, atau &ldquo;Pemilihan Karyawan Terbaik&rdquo;), atau klik tombol <strong>Mulai Studi Kasus Baru</strong> untuk memulai dari template bersih.
          </li>
          <li>
            Di <strong>Tab 1</strong>, Anda dapat langsung mengedit nama kriteria, menambah kriteria baru, menghapus kriteria, dan mengatur bobot hingga indikator <strong>&Sigma;W = 1.00</strong> berwarna hijau.
          </li>
          <li>
            Buka <strong>Tab 2 (Matriks Subkriteria)</strong>: ubah nama subkriteria, ganti arah <strong>Benefit / Inversi</strong>, tambah atau hapus subkriteria pada tiap kriteria, serta ubah nama alternatif langsung di kolom header atau tambah/hapus alternatif.
          </li>
          <li>
            Masukkan skor <strong>1–5</strong> untuk setiap alternatif, lalu klik <strong>Hitung &amp; Lihat Hasil MFEP</strong> untuk melihat hasil tabel, grafik TWE, dan mengunduh file Excel (<code>.xlsx</code>).
          </li>
        </ol>
      </section>
    </div>
  );
}
