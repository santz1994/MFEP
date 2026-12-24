"use client";

import React, { useState } from "react";
import { BookOpen, X } from "lucide-react";
import { ParameterRubricItem } from "@/types/mfep";

interface ParameterModalProps {
  isOpen: boolean;
  onClose: () => void;
  rubric: ParameterRubricItem[];
}

export default function ParameterModal({
  isOpen,
  onClose,
  rubric,
}: ParameterModalProps) {
  const [selectedCriterion, setSelectedCriterion] = useState<string>("ALL");

  if (!isOpen) return null;

  const criterionCodes = Array.from(new Set(rubric.map((r) => r.criterion_code)));
  const filtered =
    selectedCriterion === "ALL"
      ? rubric
      : rubric.filter((item) => item.criterion_code === selectedCriterion);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="parameter-modal-title"
    >
      <div className="flex max-h-[90vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between bg-brand-navy px-6 py-4 text-white">
          <div className="flex items-center gap-2.5">
            <BookOpen className="h-5 w-5 text-amber-300" />
            <div>
              <h3 id="parameter-modal-title" className="text-base font-bold">
                Standar Parameter Pemberian Nilai Skala 1–5 (19 Subkriteria MFEP)
              </h3>
              <p className="text-xs text-slate-200">
                Acuan objektif penilaian kafe. Indikator bertanda (*) bertipe Inversi (Cost) yang skalanya sudah dibalik sehingga 5 selalu terbaik.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-200 transition hover:bg-white/10 hover:text-white"
            aria-label="Tutup modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Filter Bar */}
        <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 bg-slate-50 px-6 py-3">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Filter Kriteria:
          </span>
          <button
            type="button"
            onClick={() => setSelectedCriterion("ALL")}
            className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
              selectedCriterion === "ALL"
                ? "bg-brand-navy text-white"
                : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-slate-100"
            }`}
          >
            Semua ({rubric.length})
          </button>
          {criterionCodes.map((code) => (
            <button
              key={code}
              type="button"
              onClick={() => setSelectedCriterion(code)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                selectedCriterion === code
                  ? "bg-brand-navy text-white"
                  : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-slate-100"
              }`}
            >
              {code}
            </button>
          ))}
        </div>

        {/* Table Content */}
        <div className="flex-1 overflow-auto p-6">
          <div className="overflow-x-auto rounded-xl border border-slate-200">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-brand-teal text-white">
                <tr>
                  <th className="px-3 py-2.5 text-center font-semibold">Kode</th>
                  <th className="px-3 py-2.5 text-left font-semibold">Subkriteria</th>
                  <th className="px-3 py-2.5 text-center font-semibold">Arah</th>
                  <th className="px-3 py-2.5 text-left font-semibold">1 (Sangat Kurang)</th>
                  <th className="px-3 py-2.5 text-left font-semibold">2 (Kurang)</th>
                  <th className="px-3 py-2.5 text-left font-semibold">3 (Cukup)</th>
                  <th className="px-3 py-2.5 text-left font-semibold">4 (Baik)</th>
                  <th className="px-3 py-2.5 text-left font-semibold">5 (Sangat Baik)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 bg-white">
                {filtered.map((item, idx) => (
                  <tr key={item.code} className={idx % 2 === 1 ? "bg-slate-50/70" : ""}>
                    <td className="px-3 py-2.5 text-center font-bold text-brand-navy">
                      {item.code}
                    </td>
                    <td className="px-3 py-2.5 font-medium text-slate-900">
                      <div>{item.subcriterion_name}</div>
                      <div className="text-[11px] text-slate-500">{item.criterion_name}</div>
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      <span
                        className={`inline-flex rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          item.direction === "inversi"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-sky-100 text-sky-800"
                        }`}
                      >
                        {item.direction === "inversi" ? "Inversi" : "Benefit"}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-slate-700">{item.scale_1}</td>
                    <td className="px-3 py-2.5 text-slate-700">{item.scale_2}</td>
                    <td className="px-3 py-2.5 text-slate-700">{item.scale_3}</td>
                    <td className="px-3 py-2.5 text-slate-700">{item.scale_4}</td>
                    <td className="px-3 py-2.5 font-medium text-emerald-900">{item.scale_5}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-6 py-3">
          <p className="text-xs text-slate-600">
            *Indikator biaya (Kecepatan, Keterjangkauan, Jarak) sudah diinversi ke skala 1–5 agar seragam searah benefit.
          </p>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-brand-navy px-4 py-2 text-xs font-semibold text-white transition hover:bg-slate-800"
          >
            Tutup Panduan
          </button>
        </div>
      </div>
    </div>
  );
}
