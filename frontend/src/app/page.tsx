"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Award,
  BarChart3,
  BookOpenCheck,
  Download,
  FileText,
  Layers,
  Printer,
  RefreshCw,
  SlidersHorizontal,
  Table2,
} from "lucide-react";
import MfepGuideTab from "@/components/MfepGuideTab";
import MfepResultTable from "@/components/MfepResultTable";
import ParameterModal from "@/components/ParameterModal";
import PivotVisualDashboard from "@/components/PivotVisualDashboard";
import SubcriteriaMatrix from "@/components/SubcriteriaMatrix";
import WeightEditor from "@/components/WeightEditor";
import {
  calculateMfep,
  exportMfepExcel,
  exportMfepPdf,
  fetchMfepPreset,
} from "@/lib/api";
import {
  Alternative,
  Criterion,
  MfepCalculationResponse,
  MfepPresetResponse,
  ReportType,
  SubcriterionDirection,
} from "@/types/mfep";

type ActiveTab = "weights" | "matrix" | "results" | "guide";

const WEIGHT_TOLERANCE = 1e-4;

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("weights");
  const [preset, setPreset] = useState<MfepPresetResponse | null>(null);
  const [studyTitle, setStudyTitle] = useState<string>(
    "SPK Pemilihan Kafe Terbaik di Purwakarta"
  );
  const [criteria, setCriteria] = useState<Criterion[]>([]);
  const [alternatives, setAlternatives] = useState<Alternative[]>([]);
  const [calculation, setCalculation] = useState<MfepCalculationResponse | null>(
    null
  );

  const [isLoadingPreset, setIsLoadingPreset] = useState(true);
  const [isCalculating, setIsCalculating] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [isExportingPdf, setIsExportingPdf] = useState(false);
  const [pdfReportType, setPdfReportType] = useState<ReportType>("executive");
  const [isParameterModalOpen, setIsParameterModalOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const totalWeight = useMemo(
    () => criteria.reduce((sum, item) => sum + (Number(item.weight) || 0), 0),
    [criteria]
  );

  const totalSubcriteria = useMemo(
    () => criteria.reduce((sum, c) => sum + c.subcriteria.length, 0),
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
      setStudyTitle(data.title);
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

  const handleCriterionNameChange = (code: string, name: string) => {
    setCriteria((prev) =>
      prev.map((c) => (c.code === code ? { ...c, name } : c))
    );
  };

  const handleCriterionDescriptionChange = (
    code: string,
    description: string
  ) => {
    setCriteria((prev) =>
      prev.map((c) => (c.code === code ? { ...c, description } : c))
    );
  };

  const handleAddCriterion = (name: string, weight: number) => {
    const existingNums = criteria
      .map((c) => {
        const match = /^C(\d+)$/i.exec(c.code);
        return match ? parseInt(match[1], 10) : 0;
      })
      .filter((n) => !Number.isNaN(n));
    const nextNum = existingNums.length > 0 ? Math.max(...existingNums) + 1 : 1;
    const newCode = `C${nextNum}`;
    const firstSubCode = `${newCode}.1`;

    const newCriterion: Criterion = {
      code: newCode,
      name,
      weight,
      description: "",
      subcriteria: [
        {
          code: firstSubCode,
          name: `Indikator ${firstSubCode}`,
          direction: "benefit",
          description: "",
        },
      ],
    };

    setCriteria((prev) => [...prev, newCriterion]);
    setAlternatives((prev) =>
      prev.map((alt) => ({
        ...alt,
        scores: { ...alt.scores, [firstSubCode]: 3 },
      }))
    );
  };

  const handleRemoveCriterion = (code: string) => {
    if (criteria.length <= 1) return;
    const target = criteria.find((c) => c.code === code);
    const subCodesToRemove = new Set(
      target ? target.subcriteria.map((s) => s.code) : []
    );

    setCriteria((prev) => prev.filter((c) => c.code !== code));
    setAlternatives((prev) =>
      prev.map((alt) => {
        const nextScores: Record<string, number> = {};
        for (const [k, v] of Object.entries(alt.scores)) {
          if (!subCodesToRemove.has(k)) {
            nextScores[k] = v;
          }
        }
        return { ...alt, scores: nextScores };
      })
    );
  };

  const handleStartCustomStudy = () => {
    const customCriteria: Criterion[] = [
      {
        code: "C1",
        name: "Kriteria 1 (Misal: Kualitas)",
        weight: 0.4,
        description: "Keterangan kriteria 1",
        subcriteria: [
          { code: "C1.1", name: "Subkriteria 1.1", direction: "benefit", description: "" },
          { code: "C1.2", name: "Subkriteria 1.2", direction: "benefit", description: "" },
        ],
      },
      {
        code: "C2",
        name: "Kriteria 2 (Misal: Harga / Biaya)",
        weight: 0.35,
        description: "Keterangan kriteria 2",
        subcriteria: [
          { code: "C2.1", name: "Keterjangkauan*", direction: "inversi", description: "" },
          { code: "C2.2", name: "Kesesuaian nilai", direction: "benefit", description: "" },
        ],
      },
      {
        code: "C3",
        name: "Kriteria 3 (Misal: Layanan / Fitur)",
        weight: 0.25,
        description: "Keterangan kriteria 3",
        subcriteria: [
          { code: "C3.1", name: "Subkriteria 3.1", direction: "benefit", description: "" },
        ],
      },
    ];

    const customAlternatives: Alternative[] = [
      {
        code: "A1",
        name: "Alternatif 1",
        scores: { "C1.1": 4, "C1.2": 4, "C2.1": 3, "C2.2": 4, "C3.1": 4 },
      },
      {
        code: "A2",
        name: "Alternatif 2",
        scores: { "C1.1": 5, "C1.2": 4, "C2.1": 4, "C2.2": 4, "C3.1": 5 },
      },
      {
        code: "A3",
        name: "Alternatif 3",
        scores: { "C1.1": 3, "C1.2": 3, "C2.1": 5, "C2.2": 3, "C3.1": 3 },
      },
    ];

    setStudyTitle("Studi Kasus SPK MFEP Kustom");
    setCriteria(customCriteria);
    setAlternatives(customAlternatives);
    runCalculation(customCriteria, customAlternatives, false);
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

  const handleAlternativeNameChange = (altCode: string, name: string) => {
    setAlternatives((prev) =>
      prev.map((alt) => (alt.code === altCode ? { ...alt, name } : alt))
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

  const handleSubcriterionChange = (
    criterionCode: string,
    subCode: string,
    updates: { name?: string; direction?: SubcriterionDirection }
  ) => {
    setCriteria((prev) =>
      prev.map((c) =>
        c.code === criterionCode
          ? {
              ...c,
              subcriteria: c.subcriteria.map((s) =>
                s.code === subCode ? { ...s, ...updates } : s
              ),
            }
          : c
      )
    );
  };

  const handleAddSubcriterion = (
    criterionCode: string,
    name: string,
    direction: SubcriterionDirection
  ) => {
    const targetCrit = criteria.find((c) => c.code === criterionCode);
    if (!targetCrit) return;

    const existingNums = targetCrit.subcriteria
      .map((s) => {
        const parts = s.code.split(".");
        return parts.length > 1 ? parseInt(parts[parts.length - 1], 10) : 0;
      })
      .filter((n) => !Number.isNaN(n));
    const nextNum = existingNums.length > 0 ? Math.max(...existingNums) + 1 : 1;
    const newSubCode = `${criterionCode}.${nextNum}`;

    setCriteria((prev) =>
      prev.map((c) =>
        c.code === criterionCode
          ? {
              ...c,
              subcriteria: [
                ...c.subcriteria,
                { code: newSubCode, name, direction, description: "" },
              ],
            }
          : c
      )
    );

    setAlternatives((prev) =>
      prev.map((alt) => ({
        ...alt,
        scores: { ...alt.scores, [newSubCode]: 3 },
      }))
    );
  };

  const handleRemoveSubcriterion = (criterionCode: string, subCode: string) => {
    const targetCrit = criteria.find((c) => c.code === criterionCode);
    if (!targetCrit || targetCrit.subcriteria.length <= 1) return;

    setCriteria((prev) =>
      prev.map((c) =>
        c.code === criterionCode
          ? {
              ...c,
              subcriteria: c.subcriteria.filter((s) => s.code !== subCode),
            }
          : c
      )
    );

    setAlternatives((prev) =>
      prev.map((alt) => {
        const nextScores = { ...alt.scores };
        delete nextScores[subCode];
        return { ...alt, scores: nextScores };
      })
    );
  };

  const handleResetPreset = () => {
    if (!preset) return;
    setStudyTitle(preset.title);
    const clonedCriteria = structuredClone(preset.criteria);
    const clonedAlternatives = structuredClone(preset.alternatives);
    setCriteria(clonedCriteria);
    setAlternatives(clonedAlternatives);
    runCalculation(clonedCriteria, clonedAlternatives, false);
  };

  const handleCalculateAndOpenResults = () => {
    if (!isWeightValid) {
      setErrorMessage(
        "Total bobot kriteria (ΣW) harus tepat 1.00 sebelum menghitung."
      );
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
        title: studyTitle,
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
        err instanceof Error
          ? err.message
          : "Gagal mengunduh file Excel (.xlsx)."
      );
    } finally {
      setIsExporting(false);
    }
  };

  const handleExportPdf = async (
    mode: "download" | "print",
    reportType: ReportType = pdfReportType
  ) => {
    if (!isWeightValid) return;
    setIsExportingPdf(true);
    setErrorMessage(null);
    const filename =
      reportType === "executive"
        ? "Laporan_Eksekutif_SPK_MFEP.pdf"
        : "Laporan_Operasional_SPK_MFEP.pdf";
    try {
      const blob = await exportMfepPdf({
        title: studyTitle,
        report_type: reportType,
        criteria: criteria.map((c) => ({
          code: c.code,
          name: c.name,
          weight: c.weight,
          subcriteria: c.subcriteria,
        })),
        alternatives,
      });
      const url = window.URL.createObjectURL(blob);
      if (mode === "print") {
        const win = window.open(url, "_blank", "noopener,noreferrer");
        if (!win) {
          const a = document.createElement("a");
          a.href = url;
          a.download = filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
        }
        setTimeout(() => window.URL.revokeObjectURL(url), 60_000);
      } else {
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        window.URL.revokeObjectURL(url);
      }
    } catch (err) {
      setErrorMessage(
        err instanceof Error
          ? err.message
          : "Gagal membuat laporan PDF (.pdf)."
      );
    } finally {
      setIsExportingPdf(false);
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
                <Layers className="h-7 w-7 text-amber-300" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight sm:text-2xl">
                  {studyTitle || "Aplikasi SPK Metode MFEP"}
                </h1>
                <p className="mt-1 text-xs text-slate-200 sm:text-sm">
                  Metode{" "}
                  <span className="font-semibold text-white">
                    MFEP (Multi-Factor Evaluation Process) Murni
                  </span>{" "}
                  — E = Rata-rata Subkriteria (1–5) &bull; WE = W &times; E
                  &bull; TWE = &Sigma;WE
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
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
                {criteria.length} Kriteria &bull; {totalSubcriteria} Subkriteria
                &bull; {alternatives.length} Alternatif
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
        <div className="mb-6 grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-white p-1.5 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
          <button
            type="button"
            onClick={() => setActiveTab("weights")}
            className={`flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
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
            className={`flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === "matrix"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <Table2 className="h-4 w-4" />
            <span>2. Matriks Subkriteria</span>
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
            className={`flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === "results"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <BarChart3 className="h-4 w-4" />
            <span>3. Hasil Perhitungan</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("guide")}
            className={`flex items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition ${
              activeTab === "guide"
                ? "bg-brand-navy text-white shadow-sm"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <BookOpenCheck className="h-4 w-4" />
            <span>4. Panduan &amp; Rumus MFEP</span>
          </button>
        </div>

        {/* Main Content Area */}
        {isLoadingPreset ? (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white py-20 text-slate-500 shadow-sm">
            <RefreshCw className="mb-3 h-7 w-7 animate-spin text-brand-navy" />
            <p className="text-sm font-medium">
              Memuat data preset dari FastAPI...
            </p>
          </div>
        ) : (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            {activeTab === "weights" && (
              <WeightEditor
                studyTitle={studyTitle}
                criteria={criteria}
                totalWeight={totalWeight}
                isWeightValid={isWeightValid}
                onStudyTitleChange={setStudyTitle}
                onWeightChange={handleWeightChange}
                onCriterionNameChange={handleCriterionNameChange}
                onCriterionDescriptionChange={handleCriterionDescriptionChange}
                onAddCriterion={handleAddCriterion}
                onRemoveCriterion={handleRemoveCriterion}
                onStartCustomStudy={handleStartCustomStudy}
                onResetWeights={handleResetWeights}
                onResetPreset={handleResetPreset}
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
                onAlternativeNameChange={handleAlternativeNameChange}
                onAddAlternative={handleAddAlternative}
                onRemoveAlternative={handleRemoveAlternative}
                onSubcriterionChange={handleSubcriterionChange}
                onAddSubcriterion={handleAddSubcriterion}
                onRemoveSubcriterion={handleRemoveSubcriterion}
                onResetPreset={handleResetPreset}
                onOpenParameterModal={() => setIsParameterModalOpen(true)}
                onOpenGuideTab={() => setActiveTab("guide")}
                onCalculate={handleCalculateAndOpenResults}
              />
            )}

            {activeTab === "results" && (
              <div className="space-y-6">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h2 className="text-lg font-semibold text-slate-900">
                      3. Hasil Perhitungan &amp; Pemeringkatan MFEP
                    </h2>
                    <p className="text-sm text-slate-600">
                      Matriks Nilai Evaluasi Faktor (E), Weighted Evaluation
                      (WE), Total Weighted Evaluation (TWE), dan peringkat
                      akhir.
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        runCalculation(criteria, alternatives, false)
                      }
                      disabled={!isWeightValid || isCalculating}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      <RefreshCw
                        className={`h-4 w-4 ${
                          isCalculating ? "animate-spin" : ""
                        }`}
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
                      {isExporting
                        ? "Menyiapkan Excel..."
                        : "Unduh Excel (.xlsx)"}
                    </button>
                  </div>
                </div>

                {/* Panel Pilihan 2 Jenis Cetak Laporan PDF */}
                <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-slate-50/90 p-4 lg:flex-row lg:items-center lg:justify-between">
                  <div className="space-y-2">
                    <div className="text-xs font-bold uppercase tracking-wide text-brand-navy">
                      Pilih Jenis Cetak Laporan PDF
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <button
                        type="button"
                        onClick={() => setPdfReportType("executive")}
                        className={`rounded-lg border p-2.5 text-left transition ${
                          pdfReportType === "executive"
                            ? "border-brand-navy bg-white ring-2 ring-brand-navy/20"
                            : "border-slate-200 bg-white/70 hover:bg-white"
                        }`}
                      >
                        <div className="text-xs font-bold text-slate-900">
                          1. Laporan Eksekutif (1 Halaman)
                        </div>
                        <div className="mt-0.5 text-[11px] text-slate-600">
                          Ringkas untuk Pimpinan: KPI Validitas, Bar Chart Top 5, Donut Proporsi Keputusan &amp; Ringkasan Top 5.
                        </div>
                      </button>

                      <button
                        type="button"
                        onClick={() => setPdfReportType("operational")}
                        className={`rounded-lg border p-2.5 text-left transition ${
                          pdfReportType === "operational"
                            ? "border-brand-navy bg-white ring-2 ring-brand-navy/20"
                            : "border-slate-200 bg-white/70 hover:bg-white"
                        }`}
                      >
                        <div className="text-xs font-bold text-slate-900">
                          2. Laporan User / Operasional (Lengkap)
                        </div>
                        <div className="mt-0.5 text-[11px] text-slate-600">
                          Untuk Analis &amp; Audit: Stacked Bar WE, Radar Top 3, Column Bobot, Matriks Lengkap &amp; Lampiran.
                        </div>
                      </button>
                    </div>
                  </div>

                  <div className="flex shrink-0 flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleExportPdf("download", pdfReportType)}
                      disabled={!isWeightValid || isExportingPdf || !calculation}
                      className="inline-flex items-center gap-2 rounded-lg bg-rose-700 px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-rose-800 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      <FileText className="h-4 w-4" />
                      {isExportingPdf
                        ? "Menyiapkan PDF..."
                        : pdfReportType === "executive"
                        ? "Unduh PDF Eksekutif"
                        : "Unduh PDF Operasional"}
                    </button>

                    <button
                      type="button"
                      onClick={() => handleExportPdf("print", pdfReportType)}
                      disabled={!isWeightValid || isExportingPdf || !calculation}
                      className="inline-flex items-center gap-2 rounded-lg bg-brand-navy px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      <Printer className="h-4 w-4" />
                      Cetak PDF
                    </button>
                  </div>
                </div>

                {!isWeightValid && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                    Total bobot kriteria saat ini{" "}
                    <strong>{totalWeight.toFixed(4)}</strong> (harus 1.00).
                    Hasil yang ditampilkan adalah perhitungan valid terakhir.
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
                    <PivotVisualDashboard
                      criteria={criteria}
                      calculation={calculation}
                    />
                    <MfepResultTable
                      criteria={criteria}
                      calculation={calculation}
                    />
                  </>
                )}
              </div>
            )}

            {activeTab === "guide" && (
              <MfepGuideTab criteria={criteria} calculation={calculation} />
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
