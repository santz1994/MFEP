"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Award,
  BarChart3,
  Coffee,
  Download,
  RefreshCw,
  SlidersHorizontal,
  Table2,
} from "lucide-react";
import MfepResultTable from "@/components/MfepResultTable";
import ParameterModal from "@/components/ParameterModal";
import SubcriteriaMatrix from "@/components/SubcriteriaMatrix";
import TweBarChart from "@/components/TweBarChart";
import WeightEditor from "@/components/WeightEditor";
import {
  calculateMfep,
  exportMfepExcel,
  fetchMfepPreset,
} from "@/lib/api";
import {
  Alternative,
  Criterion,
  MfepCalculationResponse,
  MfepPresetResponse,
} from "@/types/mfep";

type ActiveTab = "weights" | "matrix" | "results";

const WEIGHT_TOLERANCE = 1e-4;

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("weights");
  const [preset, setPreset] = useState<MfepPresetResponse | null>(null);
  const [criteria, setCriteria] = useState<Criterion[]>([]);
  const [alternatives, setAlternatives] = useState<Alternative[]>([]);
  const [calculation, setCalculation] = useState<MfepCalculationResponse | null>(
    null
  );

  const [isLoadingPreset, setIsLoadingPreset] = useState(true);
  const [isCalculating, setIsCalculating] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [isParameterModalOpen, setIsParameterModalOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const totalWeight = useMemo(
    () => criteria.reduce((sum, item) => sum + (Number(item.weight) || 0), 0),
    [criteria]
  );

  const isWeightValid = useMemo(
    () =>
      criteria.length > 0 &&
      criteria.every((c) => c.weight > 0 && c.weight <= 1) &&
      Math.abs(totalWeight - 1.0) <= WEIGHT_TOLERANCE,
    [criteria, totalWeight]
  );

  const runCalculation = useCallback(
    async (
      targetCriteria: Criterion[],
      targetAlternatives: Alternative[],
      switchToResultsTab = false
    ) => {
      setIsCalculating(true);
      setErrorMessage(null);
      try {
        const result = await calculateMfep({
          criteria: targetCriteria.map((c) => ({
            code: c.code,
            name: c.name,
            weight: c.weight,
            subcriteria: c.subcriteria,
          })),
          alternatives: targetAlternatives,
        });
        setCalculation(result);
        if (switchToResultsTab) {
          setActiveTab("results");
        }
      } catch (err) {
        setErrorMessage(
          err instanceof Error
            ? err.message
            : "Gagal menghitung MFEP di server backend."
        );
      } finally {
        setIsCalculating(false);
      }
    },
    []
  );

  const loadInitialPreset = useCallback(async () => {
    setIsLoadingPreset(true);
    setErrorMessage(null);
    try {
      const data = await fetchMfepPreset();
      setPreset(data);
      const clonedCriteria = structuredClone(data.criteria);
      const clonedAlternatives = structuredClone(data.alternatives);
      setCriteria(clonedCriteria);
      setAlternatives(clonedAlternatives);
      await runCalculation(clonedCriteria, clonedAlternatives, false);
    } catch (err) {
      setErrorMessage(
        err instanceof Error
          ? err.message
          : "Tidak dapat terhubung ke backend FastAPI. Pastikan server berjalan di NEXT_PUBLIC_API_URL."
      );
    } finally {
      setIsLoadingPreset(false);
    }
  }, [runCalculation]);

  useEffect(() => {
    loadInitialPreset();
  }, [loadInitialPreset]);

  const handleWeightChange = (code: string, weight: number) => {
    setCriteria((prev) =>
      prev.map((c) => (c.code === code ? { ...c, weight } : c))
    );
  };

  const handleResetWeights = () => {
    if (!preset) return;
    setCriteria((prev) =>
      prev.map((c) => {
        const defaultCrit = preset.criteria.find((p) => p.code === c.code);
        return defaultCrit ? { ...c, weight: defaultCrit.weight } : c;
      })
    );
  };

  const handleScoreChange = (altCode: string, subCode: string, score: number) => {
    setAlternatives((prev) =>
      prev.map((alt) =>
        alt.code === altCode
          ? { ...alt, scores: { ...alt.scores, [subCode]: score } }
          : alt
      )
    );
  };

  const handleAddAlternative = (code: string, name: string) => {
    const initialScores: Record<string, number> = {};
    for (const crit of criteria) {
      for (const sub of crit.subcriteria) {
        initialScores[sub.code] = 3;
      }
    }
    setAlternatives((prev) => [...prev, { code, name, scores: initialScores }]);
  };

  const handleRemoveAlternative = (altCode: string) => {
    setAlternatives((prev) => {
      if (prev.length <= 1) return prev;
      return prev.filter((alt) => alt.code !== altCode);
    });
  };

  const handleResetPreset = () => {
    if (!preset) return;
    const clonedCriteria = structuredClone(preset.criteria);
    const clonedAlternatives = structuredClone(preset.alternatives);
    setCriteria(clonedCriteria);
    setAlternatives(clonedAlternatives);
    runCalculation(clonedCriteria, clonedAlternatives, false);
  };

  const handleCalculateAndOpenResults = () => {
    if (!isWeightValid) {
      setErrorMessage("Total bobot kriteria (ΣW) harus tepat 1.00 sebelum menghitung.");
      return;
    }
    runCalculation(criteria, alternatives, true);
  };

  const handleExportXlsx = async () => {
    if (!isWeightValid) return;
    setIsExporting(true);
    setErrorMessage(null);
    try {
      const blob = await exportMfepExcel({
        criteria: criteria.map((c) => ({
          code: c.code,
          name: c.name,
          weight: c.weight,
          subcriteria: c.subcriteria,
        })),
        alternatives,
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "SPK_MFEP_Hasil.xlsx";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Gagal mengunduh file Excel (.xlsx)."
      );
    } finally {
      setIsExporting(false);
    }
  };

  const winner = calculation?.results[0] ?? null;

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Top Header */}
      <header className="bg-brand-navy text-white shadow-md">
        <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="flex items-start gap-3">
              <div className="rounded-xl bg-white/10 p-2.5">
                <Coffee className="h-7 w-7 text-amber-300" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight sm:text-2xl">
                  SPK Pemilihan Kafe Terbaik Purwakarta
                </h1>
                <p className="mt-1 text-xs text-slate-200 sm:text-sm">
                  Metode <span className="font-semibold text-white">MFEP (Multi-Factor Evaluation Process) Murni</span>{" "}
                  — E = Rata-rata Subkriteria (1–5) &bull; WE = W &times; E &bull; TWE = &Sigma;WE
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <span
                className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ${
                  isWeightValid
                    ? "bg-emerald-500/20 text-emerald-200 ring-1 ring-emerald-400/40"
                    : "bg-rose-500/20 text-rose-200 ring-1 ring-rose-400/40"
                }`}
              >
                &Sigma;W = {totalWeight.toFixed(2)}
              </span>
              <span className="inline-flex items-center rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-slate-100">
                {alternatives.length} Kafe &bull; 19 Subkriteria
              </span>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        {/* Error Banner */}
        {errorMessage && (
          <div className="mb-5 flex items-start justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
              <div>
                <p className="font-semibold">Terjadi Kendala</p>
                <p className="text-xs text-rose-800">{errorMessage}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={loadInitialPreset}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold text-rose-800 hover:bg-rose-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Muat Ulang
            </button>
          </div>
        )}

        {/* Navigation Tabs */}
        <div className="mb-6 flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-white p-1.5 shadow-sm">
          <button
            type="button"
            onClick={() => setActiveTab("weights")}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === "weights"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <SlidersHorizontal className="h-4 w-4" />
            <span>1. Bobot Kriteria (W)</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("matrix")}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === "matrix"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <Table2 className="h-4 w-4" />
            <span>2. Matriks 19 Subkriteria</span>
          </button>

          <button
            type="button"
            onClick={() => {
              if (isWeightValid) {
                runCalculation(criteria, alternatives, true);
              } else {
                setActiveTab("results");
              }
            }}
            className={`flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === "results"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <BarChart3 className="h-4 w-4" />
            <span>3. Hasil Perhitungan MFEP</span>
          </button>
        </div>

        {/* Main Content Area */}
        {isLoadingPreset ? (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white py-20 text-slate-500 shadow-sm">
            <RefreshCw className="mb-3 h-7 w-7 animate-spin text-brand-navy" />
            <p className="text-sm font-medium">
              Memuat data preset Kafe Purwakarta dari FastAPI...
            </p>
          </div>
        ) : (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            {activeTab === "weights" && (
              <WeightEditor
                criteria={criteria}
                totalWeight={totalWeight}
                isWeightValid={isWeightValid}
                onWeightChange={handleWeightChange}
                onResetWeights={handleResetWeights}
                onNextTab={() => setActiveTab("matrix")}
              />
            )}

            {activeTab === "matrix" && (
              <SubcriteriaMatrix
                criteria={criteria}
                alternatives={alternatives}
                isWeightValid={isWeightValid}
                isCalculating={isCalculating}
                onScoreChange={handleScoreChange}
                onAddAlternative={handleAddAlternative}
                onRemoveAlternative={handleRemoveAlternative}
                onResetPreset={handleResetPreset}
                onOpenParameterModal={() => setIsParameterModalOpen(true)}
                onCalculate={handleCalculateAndOpenResults}
              />
            )}

            {activeTab === "results" && (
              <div className="space-y-6">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">
                      3. Hasil Perhitungan & Pemeringkatan MFEP
                    </h2>
                    <p className="text-sm text-slate-600">
                      Matriks Nilai Evaluasi Faktor (E), Weighted Evaluation (WE), Total Weighted Evaluation (TWE), dan peringkat akhir.
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => runCalculation(criteria, alternatives, false)}
                      disabled={!isWeightValid || isCalculating}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <RefreshCw
                        className={`h-4 w-4 ${isCalculating ? "animate-spin" : ""}`}
                      />
                      Hitung Ulang
                    </button>

                    <button
                      type="button"
                      onClick={handleExportXlsx}
                      disabled={!isWeightValid || isExporting || !calculation}
                      className="inline-flex items-center gap-2 rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      <Download className="h-4 w-4" />
                      {isExporting ? "Menyiapkan Excel..." : "Unduh Excel (.xlsx)"}
                    </button>
                  </div>
                </div>

                {!isWeightValid && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                    Total bobot kriteria saat ini <strong>{totalWeight.toFixed(4)}</strong> (harus 1.00). Hasil yang ditampilkan adalah perhitungan valid terakhir.
                  </div>
                )}

                {winner && (
                  <div className="flex flex-col gap-4 rounded-2xl border border-emerald-200 bg-gradient-to-r from-emerald-50 via-white to-teal-50 p-5 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex items-center gap-4">
                      <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm">
                        <Award className="h-7 w-7" />
                      </div>
                      <div>
                        <span className="inline-flex items-center rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide text-emerald-800">
                          Peringkat #1 &bull; {winner.status}
                        </span>
                        <h3 className="mt-1 text-xl font-bold text-slate-900">
                          {winner.code} — {winner.name}
                        </h3>
                      </div>
                    </div>
                    <div className="rounded-xl bg-white px-5 py-3 text-right shadow-sm ring-1 ring-emerald-200">
                      <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                        Skor Akhir TWE
                      </div>
                      <div className="text-2xl font-extrabold tabular-nums text-emerald-700">
                        {winner.twe.toFixed(4)}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        ({winner.twe.toFixed(2)} / 5.00)
                      </div>
                    </div>
                  </div>
                )}

                {calculation && (
                  <>
                    <MfepResultTable
                      criteria={criteria}
                      calculation={calculation}
                    />
                    <TweBarChart results={calculation.results} />
                  </>
                )}
              </div>
            )}
          </div>
        )}
      </main>

      {/* Parameter Reference Modal */}
      <ParameterModal
        isOpen={isParameterModalOpen}
        onClose={() => setIsParameterModalOpen(false)}
        rubric={preset?.parameter_rubric ?? []}
      />
    </div>
  );
}
