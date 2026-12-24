"use client";

import React, { useState } from "react";
import {
  BookOpen,
  Calculator,
  Plus,
  RotateCcw,
  Trash2,
} from "lucide-react";
import { Alternative, Criterion } from "@/types/mfep";

interface SubcriteriaMatrixProps {
  criteria: Criterion[];
  alternatives: Alternative[];
  isWeightValid: boolean;
  isCalculating: boolean;
  onScoreChange: (altCode: string, subCode: string, score: number) => void;
  onAddAlternative: (code: string, name: string) => void;
  onRemoveAlternative: (altCode: string) => void;
  onResetPreset: () => void;
  onOpenParameterModal: () => void;
  onCalculate: () => void;
}

export default function SubcriteriaMatrix({
  criteria,
  alternatives,
  isWeightValid,
  isCalculating,
  onScoreChange,
  onAddAlternative,
  onRemoveAlternative,
  onResetPreset,
  onOpenParameterModal,
  onCalculate,
}: SubcriteriaMatrixProps) {
  const [newCafeName, setNewCafeName] = useState("");
  const [showAddForm, setShowAddForm] = useState(false);

  const handleAddSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newCafeName.trim();
    if (!trimmed) return;

    // Buat kode otomatis berikutnya (A6, A7, ...)
    const existingNums = alternatives
      .map((a) => {
        const match = /^A(\d+)$/i.exec(a.code);
        return match ? parseInt(match[1], 10) : 0;
      })
      .filter((n) => !Number.isNaN(n));
    const nextNum = existingNums.length > 0 ? Math.max(...existingNums) + 1 : 1;
    const nextCode = `A${nextNum}`;

    onAddAlternative(nextCode, trimmed);
    setNewCafeName("");
    setShowAddForm(false);
  };

  return (
    <div className="space-y-5">
      {/* Header & Action Bar */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            2. Matriks Penilaian 19 Subkriteria (Skala 1–5)
          </h2>
          <p className="text-sm text-slate-600">
            Ubah skor 1–5 pada setiap subkriteria. Nilai Evaluasi Faktor (
            <span className="font-semibold text-slate-900">E</span>) tiap kriteria utama dihitung otomatis dari rata-rata subkriterianya.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onOpenParameterModal}
            className="inline-flex items-center gap-1.5 rounded-lg border border-brand-teal/40 bg-brand-soft px-3.5 py-2 text-xs font-semibold text-brand-navy transition hover:bg-sky-100"
          >
            <BookOpen className="h-4 w-4" />
            Standar Parameter 1–5
          </button>

          <button
            type="button"
            onClick={() => setShowAddForm((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <Plus className="h-4 w-4" />
            Tambah Kafe
          </button>

          <button
            type="button"
            onClick={onResetPreset}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Preset Purwakarta
          </button>
        </div>
      </div>

      {/* Form Tambah Alternatif Kafe */}
      {showAddForm && (
        <form
          onSubmit={handleAddSubmit}
          className="flex flex-col gap-3 rounded-xl border border-sky-200 bg-sky-50/70 p-4 sm:flex-row sm:items-center"
        >
          <input
            type="text"
            value={newCafeName}
            onChange={(e) => setNewCafeName(e.target.value)}
            placeholder="Masukkan nama kafe baru (misal: Kopi Kenangan Purwakarta)"
            className="flex-1 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
            required
          />
          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="rounded-lg bg-brand-navy px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800"
            >
              Simpan Kafe
            </button>
            <button
              type="button"
              onClick={() => {
                setShowAddForm(false);
                setNewCafeName("");
              }}
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Batal
            </button>
          </div>
        </form>
      )}

      {/* Matriks 19 Subkriteria */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-brand-teal text-white">
            <tr>
              <th className="px-3 py-3 text-center font-semibold">Kode</th>
              <th className="px-3 py-3 text-left font-semibold">Subkriteria</th>
              <th className="px-3 py-3 text-center font-semibold">Arah</th>
              {alternatives.map((alt) => (
                <th key={alt.code} className="min-w-[130px] px-3 py-3 text-center font-semibold">
                  <div className="flex flex-col items-center gap-1">
                    <div className="flex items-center gap-1.5">
                      <span className="rounded bg-white/15 px-1.5 py-0.5 text-[11px] font-bold">
                        {alt.code}
                      </span>
                      {alternatives.length > 1 && (
                        <button
                          type="button"
                          onClick={() => onRemoveAlternative(alt.code)}
                          className="rounded p-0.5 text-rose-200 transition hover:bg-rose-500/30 hover:text-white"
                          title={`Hapus ${alt.name}`}
                          aria-label={`Hapus ${alt.name}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                    <span className="line-clamp-2 text-[11px] font-normal text-slate-100">
                      {alt.name}
                    </span>
                  </div>
                </th>
              ))}
            </tr>
          </thead>

          <tbody className="divide-y divide-slate-200">
            {criteria.map((criterion) => (
              <React.Fragment key={criterion.code}>
                {/* Group Header Row */}
                <tr className="bg-slate-100/90">
                  <td
                    colSpan={3 + alternatives.length}
                    className="px-3 py-2 font-bold text-brand-navy"
                  >
                    {criterion.code}. {criterion.name}{" "}
                    <span className="ml-2 font-normal text-slate-600">
                      (Bobot W = {criterion.weight.toFixed(2)})
                    </span>
                  </td>
                </tr>

                {/* Subcriteria Rows */}
                {criterion.subcriteria.map((sub) => (
                  <tr key={sub.code} className="hover:bg-slate-50">
                    <td className="px-3 py-2 text-center font-semibold text-slate-700">
                      {sub.code}
                    </td>
                    <td className="px-3 py-2">
                      <div className="font-medium text-slate-900">{sub.name}</div>
                      {sub.description && (
                        <div className="text-[11px] text-slate-500">{sub.description}</div>
                      )}
                    </td>
                    <td className="px-3 py-2 text-center">
                      <span
                        className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          sub.direction === "inversi"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-sky-100 text-sky-800"
                        }`}
                      >
                        {sub.direction === "inversi" ? "Inversi" : "Benefit"}
                      </span>
                    </td>
                    {alternatives.map((alt) => {
                      const val = alt.scores[sub.code] ?? 3;
                      return (
                        <td key={`${alt.code}-${sub.code}`} className="px-2 py-1.5 text-center">
                          <select
                            value={val}
                            onChange={(e) =>
                              onScoreChange(alt.code, sub.code, Number(e.target.value))
                            }
                            aria-label={`Skor ${alt.code} untuk ${sub.code}`}
                            className="w-16 rounded-md border border-slate-300 bg-amber-50/70 px-2 py-1 text-center text-xs font-semibold text-slate-900 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
                          >
                            {[1, 2, 3, 4, 5].map((n) => (
                              <option key={n} value={n}>
                                {n}
                              </option>
                            ))}
                          </select>
                        </td>
                      );
                    })}
                  </tr>
                ))}

                {/* Subtotal Rata-rata E Row */}
                <tr className="bg-brand-soft font-semibold text-brand-navy">
                  <td className="px-3 py-2 text-center">{criterion.code}</td>
                  <td colSpan={2} className="px-3 py-2">
                    Rata-rata {criterion.code} (Nilai Evaluasi Faktor E)
                  </td>
                  {alternatives.map((alt) => {
                    const scores = criterion.subcriteria.map(
                      (s) => alt.scores[s.code] ?? 3
                    );
                    const avgE =
                      scores.reduce((sum, v) => sum + v, 0) / scores.length;
                    return (
                      <td
                        key={`avg-${criterion.code}-${alt.code}`}
                        className="px-3 py-2 text-center tabular-nums"
                      >
                        {avgE.toFixed(2)}
                      </td>
                    );
                  })}
                </tr>
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>

      {/* Bottom Action */}
      <div className="flex flex-col items-start justify-between gap-3 sm:flex-row sm:items-center">
        <p className="text-xs text-slate-500">
          *Indikator bertipe Inversi (Cost): semakin kecil waktu tunggu, harga, atau jarak, semakin tinggi skor (5 = terbaik).
        </p>

        <button
          type="button"
          onClick={onCalculate}
          disabled={!isWeightValid || isCalculating}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-navy px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
        >
          <Calculator className="h-4 w-4" />
          {isCalculating ? "Menghitung MFEP..." : "Hitung & Lihat Hasil MFEP"}
        </button>
      </div>
    </div>
  );
}
