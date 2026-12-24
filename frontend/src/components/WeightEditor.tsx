"use client";

import React, { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FilePlus2,
  Plus,
  RotateCcw,
  Trash2,
} from "lucide-react";
import { Criterion } from "@/types/mfep";

interface WeightEditorProps {
  studyTitle: string;
  criteria: Criterion[];
  totalWeight: number;
  isWeightValid: boolean;
  onStudyTitleChange: (title: string) => void;
  onWeightChange: (code: string, weight: number) => void;
  onCriterionNameChange: (code: string, name: string) => void;
  onCriterionDescriptionChange: (code: string, description: string) => void;
  onAddCriterion: (name: string, weight: number) => void;
  onRemoveCriterion: (code: string) => void;
  onStartCustomStudy: () => void;
  onResetWeights: () => void;
  onResetPreset: () => void;
  onNextTab: () => void;
}

export default function WeightEditor({
  studyTitle,
  criteria,
  totalWeight,
  isWeightValid,
  onStudyTitleChange,
  onWeightChange,
  onCriterionNameChange,
  onCriterionDescriptionChange,
  onAddCriterion,
  onRemoveCriterion,
  onStartCustomStudy,
  onResetWeights,
  onResetPreset,
  onNextTab,
}: WeightEditorProps) {
  const [showAddForm, setShowAddForm] = useState(false);
  const [newCritName, setNewCritName] = useState("");
  const [newCritWeight, setNewCritWeight] = useState("0.10");

  const diff = Number((1 - totalWeight).toFixed(4));

  const handleAddSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newCritName.trim();
    const parsedWeight = parseFloat(newCritWeight);
    if (!trimmed || Number.isNaN(parsedWeight) || parsedWeight <= 0) return;
    onAddCriterion(trimmed, parsedWeight);
    setNewCritName("");
    setNewCritWeight("0.10");
    setShowAddForm(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            1. Studi Kasus &amp; Bobot Kriteria Utama (W)
          </h2>
          <p className="text-sm text-slate-600">
            Anda bisa memakai preset Kafe Purwakarta atau mengubah judul, menambah/menghapus kriteria untuk studi kasus lain. Total bobot wajib sama dengan{" "}
            <span className="font-semibold text-slate-900">1.00</span> (100%).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onStartCustomStudy}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-sky-300 bg-sky-50 px-3.5 py-2 text-xs font-semibold text-brand-navy transition hover:bg-sky-100"
          >
            <FilePlus2 className="h-4 w-4" />
            Studi Kasus Baru
          </button>

          <button
            type="button"
            onClick={() => setShowAddForm((prev) => !prev)}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <Plus className="h-4 w-4" />
            Tambah Kriteria
          </button>

          <button
            type="button"
            onClick={onResetWeights}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Bobot
          </button>

          <button
            type="button"
            onClick={onResetPreset}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" />
            Muat Preset Kafe
          </button>
        </div>
      </div>

      {/* Input Judul Studi Kasus */}
      <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
        <label
          htmlFor="study-title-input"
          className="block text-xs font-semibold uppercase tracking-wide text-slate-600"
        >
          Judul Studi Kasus SPK MFEP
        </label>
        <input
          id="study-title-input"
          type="text"
          value={studyTitle}
          onChange={(e) => onStudyTitleChange(e.target.value)}
          placeholder="Contoh: SPK Pemilihan Laptop Terbaik / Pemilihan Supplier Terbaik"
          className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-900 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
        />
      </div>

      {/* Form Tambah Kriteria */}
      {showAddForm && (
        <form
          onSubmit={handleAddSubmit}
          className="flex flex-col gap-3 rounded-xl border border-sky-200 bg-sky-50/70 p-4 sm:flex-row sm:items-end"
        >
          <div className="flex-1">
            <label className="block text-xs font-semibold text-slate-700">
              Nama Kriteria Baru
            </label>
            <input
              type="text"
              value={newCritName}
              onChange={(e) => setNewCritName(e.target.value)}
              placeholder="Misal: Performa Prosesor / Keandalan Pengiriman"
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-navy focus:outline-none"
              required
            />
          </div>
          <div className="w-full sm:w-32">
            <label className="block text-xs font-semibold text-slate-700">
              Bobot (W)
            </label>
            <input
              type="number"
              step="0.01"
              min="0.01"
              max="1"
              value={newCritWeight}
              onChange={(e) => setNewCritWeight(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-center text-sm font-semibold text-slate-900 focus:border-brand-navy focus:outline-none"
              required
            />
          </div>
          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="rounded-lg bg-brand-navy px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-800"
            >
              Simpan
            </button>
            <button
              type="button"
              onClick={() => setShowAddForm(false)}
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Batal
            </button>
          </div>
        </form>
      )}

      {/* Status Validasi Real-Time */}
      <div
        className={`flex flex-col gap-2 rounded-xl border p-4 sm:flex-row sm:items-center sm:justify-between ${
          isWeightValid
            ? "border-emerald-200 bg-emerald-50 text-emerald-900"
            : "border-rose-200 bg-rose-50 text-rose-900"
        }`}
      >
        <div className="flex items-start gap-3">
          {isWeightValid ? (
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
          ) : (
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          )}
          <div>
            <p className="text-sm font-semibold">
              {isWeightValid
                ? "Valid: Total bobot kriteria (ΣW) = 1.00"
                : `Tidak Valid: Total bobot saat ini ${totalWeight.toFixed(4)} (${
                    diff > 0
                      ? `kurang ${diff.toFixed(4)}`
                      : `lebih ${Math.abs(diff).toFixed(4)}`
                  })`}
            </p>
            <p className="text-xs opacity-85">
              {isWeightValid
                ? "Bobot siap digunakan untuk menghitung Weighted Evaluation (WE = W × E)."
                : "Sesuaikan bobot hingga ΣW tepat 1.00 agar perhitungan MFEP dapat dijalankan."}
            </p>
          </div>
        </div>
        <div className="text-right">
          <span className="text-xs uppercase tracking-wide opacity-75">
            Total &Sigma;W
          </span>
          <div className="text-2xl font-bold tabular-nums">
            {totalWeight.toFixed(2)}
          </div>
        </div>
      </div>

      {/* Tabel Input Bobot & Edit Nama Kriteria */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-brand-navy text-white">
            <tr>
              <th className="px-3 py-3 text-center font-semibold">Kode</th>
              <th className="min-w-[200px] px-3 py-3 text-left font-semibold">
                Kriteria Utama (Dapat Diedit)
              </th>
              <th className="px-3 py-3 text-center font-semibold">Subkriteria</th>
              <th className="px-3 py-3 text-center font-semibold">Bobot (W)</th>
              <th className="px-3 py-3 text-center font-semibold">Persentase</th>
              <th className="min-w-[200px] px-3 py-3 text-left font-semibold">
                Keterangan
              </th>
              <th className="px-3 py-3 text-center font-semibold">Aksi</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {criteria.map((criterion) => {
              const pct = Math.max(0, Math.min(100, criterion.weight * 100));
              return (
                <tr key={criterion.code} className="hover:bg-slate-50">
                  <td className="px-3 py-2.5 text-center font-bold text-brand-navy">
                    {criterion.code}
                  </td>
                  <td className="px-3 py-2.5">
                    <input
                      type="text"
                      value={criterion.name}
                      onChange={(e) =>
                        onCriterionNameChange(criterion.code, e.target.value)
                      }
                      aria-label={`Nama kriteria ${criterion.code}`}
                      className="w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-sm font-medium text-slate-900 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
                    />
                  </td>
                  <td className="px-3 py-2.5 text-center text-xs text-slate-600">
                    {criterion.subcriteria.length} indikator
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      max="1"
                      value={
                        Number.isNaN(criterion.weight) ? "" : criterion.weight
                      }
                      onChange={(e) => {
                        const parsed = parseFloat(e.target.value);
                        onWeightChange(
                          criterion.code,
                          Number.isNaN(parsed) ? 0 : parsed
                        );
                      }}
                      className="w-24 rounded-lg border border-slate-300 bg-amber-50/70 px-2.5 py-1.5 text-center font-semibold text-slate-900 tabular-nums focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
                      aria-label={`Bobot ${criterion.code}`}
                    />
                  </td>
                  <td className="px-3 py-2.5">
                    <div className="flex items-center justify-center gap-2">
                      <div className="h-2 w-16 overflow-hidden rounded-full bg-slate-200">
                        <div
                          className="h-full rounded-full bg-brand-teal transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <span className="w-11 text-right text-xs font-medium tabular-nums text-slate-700">
                        {(criterion.weight * 100).toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-3 py-2.5">
                    <input
                      type="text"
                      value={criterion.description}
                      onChange={(e) =>
                        onCriterionDescriptionChange(
                          criterion.code,
                          e.target.value
                        )
                      }
                      placeholder="Keterangan singkat..."
                      aria-label={`Keterangan kriteria ${criterion.code}`}
                      className="w-full rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:border-brand-navy focus:outline-none focus:ring-2 focus:ring-brand-navy/20"
                    />
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    {criteria.length > 1 ? (
                      <button
                        type="button"
                        onClick={() => onRemoveCriterion(criterion.code)}
                        className="inline-flex rounded-md p-1.5 text-rose-600 transition hover:bg-rose-50"
                        title={`Hapus kriteria ${criterion.code}`}
                        aria-label={`Hapus kriteria ${criterion.code}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    ) : (
                      <span className="text-xs text-slate-400">-</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
          <tfoot className="bg-brand-soft font-semibold text-slate-900">
            <tr>
              <td colSpan={2} className="px-3 py-3 text-center">
                Total Bobot Faktor (&Sigma;W)
              </td>
              <td className="px-3 py-3 text-center text-xs">
                {criteria.reduce((acc, c) => acc + c.subcriteria.length, 0)}{" "}
                subkriteria
              </td>
              <td
                className={`px-3 py-3 text-center tabular-nums ${
                  isWeightValid ? "text-emerald-700" : "text-rose-700"
                }`}
              >
                {totalWeight.toFixed(2)}
              </td>
              <td
                className={`px-3 py-3 text-center tabular-nums ${
                  isWeightValid ? "text-emerald-700" : "text-rose-700"
                }`}
              >
                {(totalWeight * 100).toFixed(1)}%
              </td>
              <td colSpan={2} className="px-3 py-3 text-xs text-slate-600">
                {isWeightValid ? "Valid (ΣW = 1.00)" : "Harus tepat 1.00"}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>

      <div className="flex justify-end">
        <button
          type="button"
          onClick={onNextTab}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-navy px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800"
        >
          Lanjut ke Matriks Subkriteria
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
