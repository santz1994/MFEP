"use client";

import React, { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, Layers, Radar as RadarIcon, Sparkles } from "lucide-react";
import { Criterion, MfepCalculationResponse } from "@/types/mfep";

interface PivotVisualDashboardProps {
  criteria: Criterion[];
  calculation: MfepCalculationResponse;
}

type PivotView = "ranking" | "stacked_we" | "by_criterion" | "radar_profile";

const CRITERIA_COLORS = [
  "#1B365D", // Navy
  "#0D9488", // Teal
  "#D97706", // Amber
  "#4F46E5", // Indigo
  "#E11D48", // Rose
  "#0284C7", // Sky
  "#7C3AED", // Violet
  "#16A34A", // Green
];

function scoreLabel(score: number): string {
  if (score >= 4.5) return "Sangat Baik";
  if (score >= 3.75) return "Baik";
  if (score >= 2.75) return "Cukup";
  if (score >= 1.75) return "Kurang";
  return "Sangat Kurang";
}

export default function PivotVisualDashboard({
  criteria,
  calculation,
}: PivotVisualDashboardProps) {
  const [pivotView, setPivotView] = useState<PivotView>("ranking");
  const [selectedCriterionCode, setSelectedCriterionCode] = useState<string>(
    criteria[0]?.code ?? "C1"
  );
  const [selectedAltCodes, setSelectedAltCodes] = useState<string[]>(() =>
    calculation.results.slice(0, 3).map((r) => r.code)
  );

  // Pastikan selectedCriterionCode valid bila kriteria berubah
  const activeCriterion =
    criteria.find((c) => c.code === selectedCriterionCode) ?? criteria[0];

  // Pastikan selectedAltCodes selalu sinkron dengan hasil aktif
  const validSelectedAlts = useMemo(() => {
    const available = new Set(calculation.results.map((r) => r.code));
    const filtered = selectedAltCodes.filter((c) => available.has(c));
    return filtered.length > 0
      ? filtered
      : calculation.results.slice(0, 3).map((r) => r.code);
  }, [calculation.results, selectedAltCodes]);

  const toggleAltForRadar = (code: string) => {
    setSelectedAltCodes((prev) => {
      const current = prev.filter((c) =>
        calculation.results.some((r) => r.code === c)
      );
      if (current.includes(code)) {
        return current.length > 1 ? current.filter((c) => c !== code) : current;
      }
      return [...current, code];
    });
  };

  // Data Grafik 1: Ranking TWE Horizontal
  const rankingData = useMemo(
    () =>
      calculation.results.map((item) => ({
        label: `#${item.rank} ${item.code} — ${item.name}`,
        code: item.code,
        name: item.name,
        twe: item.twe,
        rank: item.rank,
        status: item.status,
      })),
    [calculation.results]
  );

  // Data Grafik 2: Pivot Stacked WE per Kriteria
  const stackedWeData = useMemo(
    () =>
      calculation.results.map((item) => {
        const row: Record<string, string | number> = {
          label: `#${item.rank} ${item.code} — ${item.name}`,
          twe: item.twe,
        };
        for (const c of criteria) {
          row[c.code] = Number((item.weighted_evaluation[c.code] ?? 0).toFixed(4));
        }
        return row;
      }),
    [calculation.results, criteria]
  );

  // Data Grafik 3: Pivot Perbandingan per Kriteria (nilai E skala 1-5)
  const byCriterionData = useMemo(() => {
    if (!activeCriterion) return [];
    return [...calculation.results]
      .map((item) => ({
        label: `${item.code} — ${item.name}`,
        code: item.code,
        name: item.name,
        eScore: Number((item.factor_evaluation[activeCriterion.code] ?? 0).toFixed(2)),
        weScore: Number((item.weighted_evaluation[activeCriterion.code] ?? 0).toFixed(4)),
        rank: item.rank,
      }))
      .sort((a, b) => b.eScore - a.eScore);
  }, [calculation.results, activeCriterion]);

  // Data Grafik 4: Radar Profil Kekuatan Alternatif per Kriteria
  const radarData = useMemo(
    () =>
      criteria.map((c) => {
        const point: Record<string, string | number> = {
          criterion: `${c.code} (${(c.weight * 100).toFixed(0)}%)`,
          fullName: c.name,
        };
        for (const res of calculation.results) {
          if (validSelectedAlts.includes(res.code)) {
            point[res.code] = Number((res.factor_evaluation[c.code] ?? 0).toFixed(2));
          }
        }
        return point;
      }),
    [criteria, calculation.results, validSelectedAlts]
  );

  // Insight Bahasa Awam untuk Pemenang #1
  const winner = calculation.results[0];
  const runnerUp = calculation.results[1] ?? null;
  const winnerBestCriterion = useMemo(() => {
    if (!winner || criteria.length === 0) return null;
    let best = criteria[0];
    let bestVal = winner.factor_evaluation[best.code] ?? 0;
    for (const c of criteria) {
      const val = winner.factor_evaluation[c.code] ?? 0;
      if (val > bestVal) {
        best = c;
        bestVal = val;
      }
    }
    return { criterion: best, score: bestVal };
  }, [winner, criteria]);

  const chartHeight = Math.max(270, calculation.results.length * 56);

  return (
    <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      {/* Header + Pivot Mode Switcher */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h3 className="text-base font-bold text-slate-900">
            Visualisasi Grafik &amp; Pivot Interaktif (Mudah Dibaca)
          </h3>
          <p className="text-xs text-slate-600">
            Pilih sudut pandang grafik di bawah untuk melihat pemenang, sumber keunggulan per kriteria, hingga perbandingan profil antar alternatif.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5 rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setPivotView("ranking")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              pivotView === "ranking"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-white hover:text-slate-900"
            }`}
          >
            <BarChart3 className="h-3.5 w-3.5" />
            Skor Akhir (TWE)
          </button>

          <button
            type="button"
            onClick={() => setPivotView("stacked_we")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              pivotView === "stacked_we"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-white hover:text-slate-900"
            }`}
          >
            <Layers className="h-3.5 w-3.5" />
            Pivot Kontribusi (WE)
          </button>

          <button
            type="button"
            onClick={() => setPivotView("by_criterion")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              pivotView === "by_criterion"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-white hover:text-slate-900"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            Pivot per Kriteria
          </button>

          <button
            type="button"
            onClick={() => setPivotView("radar_profile")}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              pivotView === "radar_profile"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-white hover:text-slate-900"
            }`}
          >
            <RadarIcon className="h-3.5 w-3.5" />
            Profil Radar
          </button>
        </div>
      </div>

      {/* Ringkasan Bahasa Awam */}
      {winner && winnerBestCriterion && (
        <div className="rounded-xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs leading-relaxed text-slate-800">
          <span className="font-bold text-brand-navy">Intisari Mudah Dibaca: </span>
          <strong>
            {winner.code} ({winner.name})
          </strong>{" "}
          menjadi pilihan terbaik dengan skor <strong>{winner.twe.toFixed(2)} / 5.00</strong> (kategori{" "}
          <strong>{scoreLabel(winner.twe)}</strong>)
          {runnerUp && (
            <>
              , unggul <strong>+{(winner.twe - runnerUp.twe).toFixed(2)} poin</strong> dari peringkat #2 (
              {runnerUp.name})
            </>
          )}
          . Keunggulan terbesarnya ada pada kriteria{" "}
          <strong>
            {winnerBestCriterion.criterion.code} — {winnerBestCriterion.criterion.name}
          </strong>{" "}
          dengan rata-rata skor <strong>{winnerBestCriterion.score.toFixed(2)} / 5.00</strong>.
        </div>
      )}

      {/* VIEW 1: Horizontal Ranking TWE */}
      {pivotView === "ranking" && (
        <div>
          <p className="mb-2 text-xs text-slate-500">
            Semakin panjang batang ke kanan (mendekati 5.00), semakin direkomendasikan. Hijau menandakan Peringkat #1.
          </p>
          <div style={{ width: "100%", height: chartHeight }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={rankingData}
                layout="vertical"
                margin={{ top: 8, right: 64, left: 12, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 5]}
                  ticks={[0, 1, 2, 3, 4, 5]}
                  tick={{ fontSize: 12, fill: "#475569" }}
                />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={220}
                  tick={{ fontSize: 12, fill: "#1e293b", fontWeight: 500 }}
                />
                <Tooltip
                  formatter={(value: number) => [
                    `${value.toFixed(4)} (${scoreLabel(value)})`,
                    "Skor Akhir TWE",
                  ]}
                  contentStyle={{
                    borderRadius: "0.75rem",
                    border: "1px solid #cbd5e1",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="twe" radius={[0, 6, 6, 0]} barSize={28}>
                  {rankingData.map((entry) => (
                    <Cell
                      key={entry.code}
                      fill={
                        entry.rank === 1
                          ? "#15803d"
                          : entry.rank <= 3
                          ? "#1B365D"
                          : "#64748b"
                      }
                    />
                  ))}
                  <LabelList
                    dataKey="twe"
                    position="right"
                    formatter={(val: number) => val.toFixed(4)}
                    style={{ fontSize: 12, fontWeight: 700, fill: "#0f172a" }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* VIEW 2: Pivot Stacked Bar (Kontribusi WE per Kriteria) */}
      {pivotView === "stacked_we" && (
        <div>
          <p className="mb-2 text-xs text-slate-500">
            Setiap warna menunjukkan sumbangan poin (<strong>WE = W &times; E</strong>) dari masing-masing kriteria terhadap skor akhir TWE.
          </p>
          <div style={{ width: "100%", height: chartHeight + 36 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={stackedWeData}
                layout="vertical"
                margin={{ top: 8, right: 32, left: 12, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 5]}
                  ticks={[0, 1, 2, 3, 4, 5]}
                  tick={{ fontSize: 12, fill: "#475569" }}
                />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={220}
                  tick={{ fontSize: 12, fill: "#1e293b", fontWeight: 500 }}
                />
                <Tooltip
                  formatter={(value: number, name: string) => {
                    const crit = criteria.find((c) => c.code === name);
                    return [
                      `${value.toFixed(4)} poin`,
                      crit ? `${crit.code}: ${crit.name}` : name,
                    ];
                  }}
                  contentStyle={{
                    borderRadius: "0.75rem",
                    border: "1px solid #cbd5e1",
                    fontSize: "12px",
                  }}
                />
                <Legend
                  formatter={(value: string) => {
                    const crit = criteria.find((c) => c.code === value);
                    return crit
                      ? `${crit.code}: ${crit.name.split(",")[0]} (${(
                          crit.weight * 100
                        ).toFixed(0)}%)`
                      : value;
                  }}
                  wrapperStyle={{ fontSize: "12px" }}
                />
                {criteria.map((c, idx) => (
                  <Bar
                    key={c.code}
                    dataKey={c.code}
                    stackId="twe"
                    fill={CRITERIA_COLORS[idx % CRITERIA_COLORS.length]}
                    barSize={28}
                  />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* VIEW 3: Pivot per Kriteria (Pilih 1 Kriteria -> Bandingkan Semua Alternatif) */}
      {pivotView === "by_criterion" && activeCriterion && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-slate-600">
              Pilih Kriteria yang Ingin Dibandingkan:
            </span>
            {criteria.map((c) => (
              <button
                key={c.code}
                type="button"
                onClick={() => setSelectedCriterionCode(c.code)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  activeCriterion.code === c.code
                    ? "bg-brand-teal text-white shadow-sm"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {c.code}: {c.name.split(",")[0]} ({(c.weight * 100).toFixed(0)}%)
              </button>
            ))}
          </div>

          <p className="text-xs text-slate-500">
            Menampilkan perbandingan nilai rata-rata (<strong>E</strong>, skala 1–5) semua alternatif khusus pada kriteria{" "}
            <strong>
              {activeCriterion.code} — {activeCriterion.name}
            </strong>
            , diurutkan dari yang tertinggi.
          </p>

          <div style={{ width: "100%", height: chartHeight }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={byCriterionData}
                layout="vertical"
                margin={{ top: 8, right: 64, left: 12, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 5]}
                  ticks={[0, 1, 2, 3, 4, 5]}
                  tick={{ fontSize: 12, fill: "#475569" }}
                />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={220}
                  tick={{ fontSize: 12, fill: "#1e293b", fontWeight: 500 }}
                />
                <Tooltip
                  formatter={(value: number) => [
                    `${value.toFixed(2)} / 5.00 (${scoreLabel(value)})`,
                    `Rata-rata ${activeCriterion.code}`,
                  ]}
                  contentStyle={{
                    borderRadius: "0.75rem",
                    border: "1px solid #cbd5e1",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="eScore" radius={[0, 6, 6, 0]} barSize={28}>
                  {byCriterionData.map((entry, idx) => (
                    <Cell
                      key={entry.code}
                      fill={idx === 0 ? "#0D9488" : "#335C67"}
                    />
                  ))}
                  <LabelList
                    dataKey="eScore"
                    position="right"
                    formatter={(val: number) => `${val.toFixed(2)}`}
                    style={{ fontSize: 12, fontWeight: 700, fill: "#0f172a" }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* VIEW 4: Radar Profil Kekuatan Antar Alternatif */}
      {pivotView === "radar_profile" && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-slate-600">
              Pilih Alternatif untuk Dibandingkan (klik untuk aktif/nonaktif):
            </span>
            {calculation.results.map((res, idx) => {
              const active = validSelectedAlts.includes(res.code);
              const color = CRITERIA_COLORS[idx % CRITERIA_COLORS.length];
              return (
                <button
                  key={res.code}
                  type="button"
                  onClick={() => toggleAltForRadar(res.code)}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition ${
                    active
                      ? "border-transparent text-white shadow-sm"
                      : "border-slate-300 bg-white text-slate-600 hover:bg-slate-50"
                  }`}
                  style={active ? { backgroundColor: color } : undefined}
                >
                  #{res.rank} {res.code} — {res.name}
                </button>
              );
            })}
          </div>

          <p className="text-xs text-slate-500">
            Semakin luas jaring radar ke arah luar (skala 5), semakin kuat performa alternatif pada kriteria tersebut.
          </p>

          <div style={{ width: "100%", height: 340 }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData} outerRadius="72%">
                <PolarGrid stroke="#cbd5e1" />
                <PolarAngleAxis
                  dataKey="criterion"
                  tick={{ fontSize: 12, fill: "#1e293b", fontWeight: 600 }}
                />
                <PolarRadiusAxis
                  angle={90}
                  domain={[0, 5]}
                  tickCount={6}
                  tick={{ fontSize: 10, fill: "#64748b" }}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: "0.75rem",
                    border: "1px solid #cbd5e1",
                    fontSize: "12px",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                {calculation.results.map((res, idx) => {
                  if (!validSelectedAlts.includes(res.code)) return null;
                  const color = CRITERIA_COLORS[idx % CRITERIA_COLORS.length];
                  return (
                    <Radar
                      key={res.code}
                      name={`#${res.rank} ${res.code} — ${res.name}`}
                      dataKey={res.code}
                      stroke={color}
                      fill={color}
                      fillOpacity={0.18}
                      strokeWidth={2}
                    />
                  );
                })}
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}
