"use client";

import React from "react";
import { Criterion, MfepCalculationResponse } from "@/types/mfep";

interface MfepResultTableProps {
  criteria: Criterion[];
  calculation: MfepCalculationResponse;
}

export default function MfepResultTable({
  criteria,
  calculation,
}: MfepResultTableProps) {
  const getStatusBadgeClass = (rank: number) => {
    if (rank === 1) {
      return "bg-emerald-100 text-emerald-800 ring-1 ring-emerald-300";
    }
    if (rank <= 3) {
      return "bg-sky-100 text-sky-800 ring-1 ring-sky-300";
    }
    return "bg-slate-100 text-slate-700 ring-1 ring-slate-300";
  };

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-slate-200 text-xs">
        <thead>
          {/* Baris Bobot Kriteria */}
          <tr className="bg-brand-soft text-brand-navy">
            <th colSpan={2} className="border-r border-slate-200 px-3 py-2 text-center font-bold">
              Bobot Kriteria (W)
            </th>
            {criteria.map((c) => (
              <th
                key={`w-${c.code}`}
                colSpan={2}
                className="border-r border-slate-200 px-2 py-2 text-center font-bold tabular-nums"
              >
                {c.weight.toFixed(2)}
              </th>
            ))}
            <th colSpan={3} className="px-3 py-2 text-center font-bold tabular-nums">
              Total W = {calculation.total_weight.toFixed(2)}
            </th>
          </tr>

          {/* Baris Header Kriteria */}
          <tr className="bg-brand-navy text-white">
            <th rowSpan={2} className="border-r border-slate-600 px-3 py-2.5 text-center font-semibold">
              Kode
            </th>
            <th rowSpan={2} className="min-w-[180px] border-r border-slate-600 px-3 py-2.5 text-left font-semibold">
              Alternatif Kafe
            </th>
            {criteria.map((c) => (
              <th
                key={`h-${c.code}`}
                colSpan={2}
                className="border-b border-r border-slate-600 px-2 py-2 text-center font-semibold"
              >
                {c.code}: {c.name.split(",")[0]}
              </th>
            ))}
            <th rowSpan={2} className="border-r border-slate-600 px-3 py-2.5 text-center font-semibold">
              TWE
            </th>
            <th rowSpan={2} className="border-r border-slate-600 px-3 py-2.5 text-center font-semibold">
              Rank
            </th>
            <th rowSpan={2} className="min-w-[140px] px-3 py-2.5 text-center font-semibold">
              Status
            </th>
          </tr>

          {/* Baris Subheader E / WE */}
          <tr className="bg-brand-teal text-white">
            {criteria.map((c) => (
              <React.Fragment key={`sub-${c.code}`}>
                <th className="border-r border-slate-500/60 px-2 py-1.5 text-center font-medium">
                  E
                </th>
                <th className="border-r border-slate-500/60 px-2 py-1.5 text-center font-medium">
                  WE
                </th>
              </React.Fragment>
            ))}
          </tr>
        </thead>

        <tbody className="divide-y divide-slate-200">
          {calculation.results.map((res, idx) => {
            const isWinner = res.rank === 1;
            return (
              <tr
                key={res.code}
                className={
                  isWinner
                    ? "bg-emerald-50/90 font-semibold text-slate-900"
                    : idx % 2 === 1
                    ? "bg-slate-50/70"
                    : "bg-white"
                }
              >
                <td className="border-r border-slate-200 px-3 py-2.5 text-center font-bold text-brand-navy">
                  {res.code}
                </td>
                <td className="border-r border-slate-200 px-3 py-2.5 text-left text-slate-900">
                  {res.name}
                </td>

                {criteria.map((c) => (
                  <React.Fragment key={`${res.code}-${c.code}`}>
                    <td className="border-r border-slate-200 px-2 py-2.5 text-right tabular-nums text-slate-700">
                      {(res.factor_evaluation[c.code] ?? 0).toFixed(2)}
                    </td>
                    <td className="border-r border-slate-200 px-2 py-2.5 text-right tabular-nums text-slate-900">
                      {(res.weighted_evaluation[c.code] ?? 0).toFixed(4)}
                    </td>
                  </React.Fragment>
                ))}

                <td className="border-r border-slate-200 px-3 py-2.5 text-right font-bold tabular-nums text-brand-navy">
                  {res.twe.toFixed(4)}
                </td>
                <td className="border-r border-slate-200 px-3 py-2.5 text-center font-bold tabular-nums">
                  {res.rank}
                </td>
                <td className="px-3 py-2.5 text-center">
                  <span
                    className={`inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${getStatusBadgeClass(
                      res.rank
                    )}`}
                  >
                    {res.status}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>

        {/* Baris Rata-rata */}
        <tfoot className="bg-brand-soft font-semibold text-slate-900">
          <tr>
            <td colSpan={2} className="border-r border-slate-200 px-3 py-2.5 text-center">
              Rata-rata {calculation.results.length} Alternatif
            </td>
            {criteria.map((c) => (
              <React.Fragment key={`avg-${c.code}`}>
                <td className="border-r border-slate-200 px-2 py-2.5 text-right tabular-nums">
                  {(calculation.averages.factor_evaluation[c.code] ?? 0).toFixed(2)}
                </td>
                <td className="border-r border-slate-200 px-2 py-2.5 text-right tabular-nums">
                  {(calculation.averages.weighted_evaluation[c.code] ?? 0).toFixed(4)}
                </td>
              </React.Fragment>
            ))}
            <td className="border-r border-slate-200 px-3 py-2.5 text-right font-bold tabular-nums text-brand-navy">
              {calculation.averages.twe.toFixed(4)}
            </td>
            <td className="border-r border-slate-200 px-3 py-2.5 text-center">-</td>
            <td className="px-3 py-2.5 text-center text-[11px] text-slate-600">
              Metode MFEP
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
