"use client";

import React, { useState } from "react";
import {
  BookOpen,
  Calculator,
  Info,
  Plus,
  RotateCcw,
  Trash2,
} from "lucide-react";
import { Alternative, Criterion, SubcriterionDirection } from "@/types/mfep";

interface SubcriteriaMatrixProps {
  criteria: Criterion[];
  alternatives: Alternative[];
  isWeightValid: boolean;
  isCalculating: boolean;
  onScoreChange: (altCode: string, subCode: string, score: number) => void;
  onAlternativeNameChange: (altCode: string, name: string) => void;
  onAddAlternative: (code: string, name: string) => void;
  onRemoveAlternative: (altCode: string) => void;
  onSubcriterionChange: (
    criterionCode: string,
    subCode: string,
    updates: { name?: string; direction?: SubcriterionDirection }
  ) => void;
  onAddSubcriterion: (
    criterionCode: string,
    name: string,
    direction: SubcriterionDirection
  ) => void;
  onRemoveSubcriterion: (criterionCode: string, subCode: string) => void;
  onResetPreset: () => void;
  onOpenParameterModal: () => void;
  onOpenGuideTab: () => void;
  onCalculate: () => void;
}

export default function SubcriteriaMatrix({
  criteria,
  alternatives,
  isWeightValid,
  isCalculating,
  onScoreChange,
  onAlternativeNameChange,
  onAddAlternative,
  onRemoveAlternative,
  onSubcriterionChange,
  onAddSubcriterion,
  onRemoveSubcriterion,
  onResetPreset,
  onOpenParameterModal,
  onOpenGuideTab,
  onCalculate,
}: SubcriteriaMatrixProps) {
  const [newAltName, setNewAltName] = useState("");
  const [showAddAltForm, setShowAddAltForm] = useState(false);

  const [addingSubForCriterion, setAddingSubForCriterion] = useState<string | null>(
    null
  );
  const [newSubName, setNewSubName] = useState("");
  const [newSubDirection, setNewSubDirection] =
    useState<SubcriterionDirection>("benefit");

  const totalSubcriteria = criteria.reduce(
    (sum, c) => sum + c.subcriteria.length,
    0
  );

  const handleAddAltSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newAltName.trim();
    if (!trimmed) return;

    const existingNums = alternatives
      .map((a) => {
        const match = /^A(\d+)$/i.exec(a.code);
        return match ? parseInt(match[1], 10) : 0;
      })
      .filter((n) => !Number.isNaN(n));
    const nextNum = existingNums.length > 0 ? Math.max(...existingNums) + 1 : 1;
    const nextCode = `A${nextNum}`;

    onAddAlternative(nextCode, trimmed);
    setNewAltName("");
    setShowAddAltForm(false);
  };

  const handleAddSubSubmit = (e: React.FormEvent, criterionCode: string) => {
    e.preventDefault();
    const trimmed = newSubName.trim();
    if (!trimmed) return;
    onAddSubcriterion(criterionCode, trimmed, newSubDirection);
    setNewSubName("");
    setNewSubDirection("benefit");
    setAddingSubForCriterion(null);
  };

  return (
    <div className="space-y-5">
      {/* Header & Action Bar */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            2. Matriks Penilaian {totalSubcriteria} Subkriteria (Skala 1–5)
          </h2>
          <p className="text-sm text-slate-600">
            Edit nama subkriteria, arah (Benefit/Inversi), nama alternatif, dan skor 1–5. Nilai Evaluasi Faktor (
            <span className="font-semibold text-slate-900">E</span>) dihitung otomatis dari rata-rata subkriteria.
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
            onClick={() => setShowAddAltForm((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <Plus className="h-4 w-4" />
            Tambah Alternatif
          </button>

          <button
            type="button"
            onClick={onResetPreset}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Preset Kafe
          </button>
        </div>
      </div>

      {/* Legenda Ringkas Skala 1-5 */}
      <div className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
          <span className="inline-flex items-center gap-1 font-bold text-brand-navy">
            <Info className="h-3.5 w-3.5" />
            Arti Skala 1–5:
          </span>
          <span className="rounded bg-rose-100 px-2 py-0.5 font-semibold text-rose-800">
            1 = Sangat Kurang
          </span>
          <span className="rounded bg-orange-100 px-2 py-0.5 font-semibold text-orange-800">
            2 = Kurang
          </span>
          <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
            3 = Cukup
          </span>
          <span className="rounded bg-sky-100 px-2 py-0.5 font-semibold text-sky-800">
            4 = Baik
          </span>
          <span className="rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800">
            5 = Sangat Baik
          </span>
        </div>
        <button
          type="button"
          onClick={onOpenGuideTab}
          className="shrink-0 text-left font-semibold text-brand-navy underline hover:text-slate-700"
        >
          Lihat Rumus &amp; Panduan MFEP &rarr;
        </button>
      </div>

      {/* Form Tambah Alternatif */}
      {showAddAltForm && (
        <form
          onSubmit={handleAddAltSubmit}
          className="flex flex-col gap-3 rounded-xl border border-sky-200 bg-sky-50/70 p-4 sm:flex-row sm:items-center"
        >
          <input
            type="text"
            value={newAltName}
            onChange={(e) => setNewAltName(e.target.value)}
            placeholder="Masukkan nama alternatif baru (misal: Laptop A / Supplier B / Kafe C)"
            className="flex-1 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
            required
          />
          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="rounded-lg bg-brand-navy px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800"
            >
              Simpan Alternatif
            </button>
            <button
              type="button"
              onClick={() => {
                setShowAddAltForm(false);
                setNewAltName("");
              }}
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Batal
            </button>
          </div>
        </form>
      )}

      {/* Matriks Subkriteria */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-brand-teal text-white">
            <tr>
              <th className="px-3 py-3 text-center font-semibold">Kode</th>
              <th className="min-w-[200px] px-3 py-3 text-left font-semibold">
                Subkriteria (Dapat Diedit)
              </th>
              <th className="px-3 py-3 text-center font-semibold">Arah</th>
              {alternatives.map((alt) => (
                <th
                  key={alt.code}
                  className="min-w-[145px] px-2.5 py-2.5 text-center font-semibold"
                >
                  <div className="flex flex-col items-center gap-1.5">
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
                    <input
                      type="text"
                      value={alt.name}
                      onChange={(e) =>
                        onAlternativeNameChange(alt.code, e.target.value)
                      }
                      aria-label={`Nama alternatif ${alt.code}`}
                      className="w-full rounded border border-white/25 bg-white/10 px-2 py-1 text-center text-[11px] font-medium text-white placeholder-slate-200 focus:border-white focus:bg-white/20 focus:outline-none"
                    />
                  </div>
                </th>
              ))}
              <th className="px-2 py-3 text-center font-semibold">Hapus</th>
            </tr>
          </thead>

          <tbody className="divide-y divide-slate-200">
            {criteria.map((criterion) => (
              <React.Fragment key={criterion.code}>
                {/* Group Header Row */}
                <tr className="bg-slate-100/90">
                  <td
                    colSpan={4 + alternatives.length}
                    className="px-3 py-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="font-bold text-brand-navy">
                          {criterion.code}. {criterion.name}
                        </span>
                        <span className="ml-2 text-slate-600">
                          (Bobot W = {criterion.weight.toFixed(2)})
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setAddingSubForCriterion(
                            addingSubForCriterion === criterion.code
                              ? null
                              : criterion.code
                          );
                          setNewSubName("");
                          setNewSubDirection("benefit");
                        }}
                        className="inline-flex items-center gap-1 rounded-md border border-brand-navy/30 bg-white px-2.5 py-1 text-[11px] font-semibold text-brand-navy transition hover:bg-brand-soft"
                      >
                        <Plus className="h-3 w-3" />
                        Tambah Subkriteria {criterion.code}
                      </button>
                    </div>
                  </td>
                </tr>

                {/* Inline Add Subcriterion Row */}
                {addingSubForCriterion === criterion.code && (
                  <tr className="bg-sky-50/80">
                    <td colSpan={4 + alternatives.length} className="px-3 py-2.5">
                      <form
                        onSubmit={(e) => handleAddSubSubmit(e, criterion.code)}
                        className="flex flex-wrap items-center gap-2"
                      >
                        <input
                          type="text"
                          value={newSubName}
                          onChange={(e) => setNewSubName(e.target.value)}
                          placeholder={`Nama subkriteria baru untuk ${criterion.code}...`}
                          className="min-w-[220px] flex-1 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-brand-navy focus:outline-none"
                          required
                        />
                        <select
                          value={newSubDirection}
                          onChange={(e) =>
                            setNewSubDirection(
                              e.target.value as SubcriterionDirection
                            )
                          }
                          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800"
                        >
                          <option value="benefit">Benefit</option>
                          <option value="inversi">Inversi (Cost)</option>
                        </select>
                        <button
                          type="submit"
                          className="rounded-md bg-brand-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                        >
                          Tambahkan
                        </button>
                        <button
                          type="button"
                          onClick={() => setAddingSubForCriterion(null)}
                          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                        >
                          Batal
                        </button>
                      </form>
                    </td>
                  </tr>
                )}

                {/* Subcriteria Rows */}
                {criterion.subcriteria.map((sub) => (
                  <tr key={sub.code} className="hover:bg-slate-50">
                    <td className="px-3 py-2 text-center font-semibold text-slate-700">
                      {sub.code}
                    </td>
                    <td className="px-3 py-2">
                      <input
                        type="text"
                        value={sub.name}
                        onChange={(e) =>
                          onSubcriterionChange(criterion.code, sub.code, {
                            name: e.target.value,
                          })
                        }
                        aria-label={`Nama subkriteria ${sub.code}`}
                        className="w-full rounded border border-slate-200 bg-white px-2 py-1 text-xs font-medium text-slate-900 focus:border-brand-navy focus:outline-none"
                      />
                    </td>
                    <td className="px-3 py-2 text-center">
                      <select
                        value={sub.direction}
                        onChange={(e) =>
                          onSubcriterionChange(criterion.code, sub.code, {
                            direction: e.target.value as SubcriterionDirection,
                          })
                        }
                        aria-label={`Arah subkriteria ${sub.code}`}
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold focus:outline-none ${
                          sub.direction === "inversi"
                            ? "border-amber-200 bg-amber-100 text-amber-800"
                            : "border-sky-200 bg-sky-100 text-sky-800"
                        }`}
                      >
                        <option value="benefit">Benefit</option>
                        <option value="inversi">Inversi</option>
                      </select>
                    </td>
                    {alternatives.map((alt) => {
                      const val = alt.scores[sub.code] ?? 3;
                      return (
                        <td
                          key={`${alt.code}-${sub.code}`}
                          className="px-2 py-1.5 text-center"
                        >
                          <select
                            value={val}
                            onChange={(e) =>
                              onScoreChange(
                                alt.code,
                                sub.code,
                                Number(e.target.value)
                              )
                            }
                            aria-label={`Skor ${alt.code} untuk ${sub.code}`}
                            className="w-24 rounded-md border border-slate-300 bg-amber-50/70 px-1.5 py-1 text-center text-xs font-semibold text-slate-900 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
                          >
                            <option value={1}>1 - Sgt Krg</option>
                            <option value={2}>2 - Kurang</option>
                            <option value={3}>3 - Cukup</option>
                            <option value={4}>4 - Baik</option>
                            <option value={5}>5 - Sgt Baik</option>
                          </select>
                        </td>
                      );
                    })}
                    <td className="px-2 py-2 text-center">
                      {criterion.subcriteria.length > 1 ? (
                        <button
                          type="button"
                          onClick={() =>
                            onRemoveSubcriterion(criterion.code, sub.code)
                          }
                          className="rounded p-1 text-rose-600 transition hover:bg-rose-50"
                          title={`Hapus subkriteria ${sub.code}`}
                          aria-label={`Hapus subkriteria ${sub.code}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      ) : (
                        <span className="text-slate-300">-</span>
                      )}
                    </td>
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
                  <td className="px-2 py-2" />
                </tr>
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>

      {/* Bottom Action */}
      <div className="flex flex-col items-start justify-between gap-3 sm:flex-row sm:items-center">
        <p className="text-xs text-slate-500">
          *Indikator bertipe Inversi (Cost): semakin kecil biaya/waktu tunggu/jarak, semakin tinggi skor (5 = terbaik, 1 = terburuk).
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
