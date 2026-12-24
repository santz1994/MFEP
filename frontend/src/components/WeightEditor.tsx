"use client";

import React from "react";
import { AlertCircle, CheckCircle2, RotateCcw, ArrowRight } from "lucide-react";
import { Criterion } from "@/types/mfep";

interface WeightEditorProps {
  criteria: Criterion[];
  totalWeight: number;
  isWeightValid: boolean;
  onWeightChange: (code: string, weight: number) => void;
  onResetWeights: () => void;
  onNextTab: () => void;
}

export default function WeightEditor({
  criteria,
  totalWeight,
  isWeightValid,
  onWeightChange,
  onResetWeights,
  onNextTab,
}: WeightEditorProps) {
  const diff = Number((1 - totalWeight).toFixed(4));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            1. Penentuan Bobot Kriteria Utama (W)
          </h2>
          <p className="text-sm text-slate-600">
            Tentukan bobot kepentingan setiap faktor utama (skala desimal 0–1). Total bobot wajib sama dengan{" "}
            <span className="font-semibold text-slate-900">1.00</span> (100%).
          </p>
        </div>

        <button
          type="button"
          onClick={onResetWeights}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
        >
          <RotateCcw className="h-4 w-4" />
          Reset Bobot Preset
        </button>
      </div>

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
                    diff > 0 ? `kurang ${diff.toFixed(4)}` : `lebih ${Math.abs(diff).toFixed(4)}`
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
          <span className="text-xs uppercase tracking-wide opacity-75">Total ΣW</span>
          <div className="text-2xl font-bold tabular-nums">
            {totalWeight.toFixed(2)}
          </div>
        </div>
      </div>

      {/* Tabel Input Bobot */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-brand-navy text-white">
            <tr>
              <th className="px-4 py-3 text-center font-semibold">Kode</th>
              <th className="px-4 py-3 text-left font-semibold">Kriteria Utama</th>
              <th className="px-4 py-3 text-center font-semibold">Subkriteria</th>
              <th className="px-4 py-3 text-center font-semibold">Bobot (W)</th>
              <th className="px-4 py-3 text-center font-semibold">Persentase</th>
              <th className="px-4 py-3 text-left font-semibold">Cakupan Penilaian</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {criteria.map((criterion) => {
              const pct = Math.max(0, Math.min(100, criterion.weight * 100));
              return (
                <tr key={criterion.code} className="hover:bg-slate-50">
                  <td className="px-4 py-3 text-center font-bold text-brand-navy">
                    {criterion.code}
                  </td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {criterion.name}
                  </td>
                  <td className="px-4 py-3 text-center text-slate-600">
                    {criterion.subcriteria.length} indikator
                  </td>
                  <td className="px-4 py-3 text-center">
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      max="1"
                      value={Number.isNaN(criterion.weight) ? "" : criterion.weight}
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
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-center gap-2">
                      <div className="h-2 w-20 overflow-hidden rounded-full bg-slate-200">
                        <div
                          className="h-full rounded-full bg-brand-teal transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                      <span className="w-12 text-right font-medium tabular-nums text-slate-700">
                        {(criterion.weight * 100).toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {criterion.description}
                  </td>
                </tr>
              );
            })}
          </tbody>
          <tfoot className="bg-brand-soft font-semibold text-slate-900">
            <tr>
              <td colSpan={2} className="px-4 py-3 text-center">
                Total Bobot Faktor (ΣW)
              </td>
              <td className="px-4 py-3 text-center">
                {criteria.reduce((acc, c) => acc + c.subcriteria.length, 0)} subkriteria
              </td>
              <td
                className={`px-4 py-3 text-center tabular-nums ${
                  isWeightValid ? "text-emerald-700" : "text-rose-700"
                }`}
              >
                {totalWeight.toFixed(2)}
              </td>
              <td
                className={`px-4 py-3 text-center tabular-nums ${
                  isWeightValid ? "text-emerald-700" : "text-rose-700"
                }`}
              >
                {(totalWeight * 100).toFixed(1)}%
              </td>
              <td className="px-4 py-3 text-xs text-slate-600">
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
          Lanjut ke Matriks 19 Subkriteria
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
