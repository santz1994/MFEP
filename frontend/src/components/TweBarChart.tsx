"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlternativeResult } from "@/types/mfep";

interface TweBarChartProps {
  results: AlternativeResult[];
}

export default function TweBarChart({ results }: TweBarChartProps) {
  const chartData = results.map((item) => ({
    label: `${item.code} — ${item.name}`,
    code: item.code,
    name: item.name,
    twe: item.twe,
    rank: item.rank,
  }));

  const chartHeight = Math.max(260, results.length * 56);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4">
        <h3 className="text-base font-semibold text-slate-900">
          Grafik Perbandingan Skor Akhir TWE (Skala 0–5)
        </h3>
        <p className="text-xs text-slate-500">
          Total Weighted Evaluation (TWE = Σ WE) diurutkan dari peringkat tertinggi ke terendah.
        </p>
      </div>

      <div style={{ width: "100%", height: chartHeight }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 8, right: 56, left: 16, bottom: 8 }}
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
              width={210}
              tick={{ fontSize: 12, fill: "#1e293b", fontWeight: 500 }}
            />
            <Tooltip
              formatter={(value: number) => [value.toFixed(4), "Skor TWE"]}
              contentStyle={{
                borderRadius: "0.75rem",
                border: "1px solid #cbd5e1",
                fontSize: "12px",
              }}
            />
            <Bar dataKey="twe" radius={[0, 6, 6, 0]} barSize={28}>
              {chartData.map((entry) => (
                <Cell
                  key={entry.code}
                  fill={entry.rank === 1 ? "#15803d" : entry.rank <= 3 ? "#1B365D" : "#64748b"}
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
  );
}
