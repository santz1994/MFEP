from app.schemas.mfep_schema import (
    AlternativeResult,
    CriteriaAverages,
    MfepCalculationRequest,
    MfepCalculationResponse,
    WEIGHT_TOLERANCE,
)


def _status_from_rank(rank: int) -> str:
    if rank == 1:
        return "Rekomendasi Terbaik"
    if rank <= 3:
        return "Alternatif Baik"
    return "Alternatif Cadangan"


def calculate_mfep(payload: MfepCalculationRequest) -> MfepCalculationResponse:
    """
    Mesin hitung Multi-Factor Evaluation Process (MFEP) MURNI (tanpa normalisasi SAW).

    Rumus:
      1. Total bobot kriteria utama: sum(W_j) == 1.00
      2. Factor Evaluation (E_ij): rata-rata skor subkriteria (skala 1-5) untuk kriteria j
      3. Weighted Evaluation (WE_ij): W_j * E_ij
      4. Total Weighted Evaluation (TWE_i): sum(WE_ij)
      5. Pemeringkatan: urutkan TWE menurun (competition ranking seperti RANK di Excel)
    """
    total_weight = sum(c.weight for c in payload.criteria)
    if abs(total_weight - 1.0) > WEIGHT_TOLERANCE:
        raise ValueError(
            f"Total bobot kriteria (ΣW) harus sama dengan 1.00 (saat ini: {total_weight:.4f})."
        )

    raw_rows: list[dict] = []

    for idx, alt in enumerate(payload.alternatives):
        factor_eval_raw: dict[str, float] = {}
        weighted_eval_raw: dict[str, float] = {}
        twe_raw = 0.0

        for criterion in payload.criteria:
            sub_codes = criterion.subcriterion_codes()
            sub_scores = [alt.scores[sub_code] for sub_code in sub_codes]
            e_val = sum(sub_scores) / len(sub_scores)
            we_val = criterion.weight * e_val

            factor_eval_raw[criterion.code] = e_val
            weighted_eval_raw[criterion.code] = we_val
            twe_raw += we_val

        raw_rows.append(
            {
                "order": idx,
                "code": alt.code,
                "name": alt.name,
                "factor_eval_raw": factor_eval_raw,
                "weighted_eval_raw": weighted_eval_raw,
                "twe_raw": twe_raw,
            }
        )

    # Urutkan menurun berdasarkan TWE (tie-breaker: urutan input asli)
    sorted_rows = sorted(raw_rows, key=lambda row: (-row["twe_raw"], row["order"]))

    results: list[AlternativeResult] = []
    prev_twe: float | None = None
    current_rank = 0

    for position, row in enumerate(sorted_rows, start=1):
        if prev_twe is None or abs(row["twe_raw"] - prev_twe) > 1e-9:
            current_rank = position
            prev_twe = row["twe_raw"]

        results.append(
            AlternativeResult(
                code=row["code"],
                name=row["name"],
                factor_evaluation={
                    code: round(val, 4) for code, val in row["factor_eval_raw"].items()
                },
                weighted_evaluation={
                    code: round(val, 4) for code, val in row["weighted_eval_raw"].items()
                },
                twe=round(row["twe_raw"], 4),
                rank=current_rank,
                status=_status_from_rank(current_rank),
            )
        )

    # Rata-rata seluruh alternatif per kriteria (mengikuti baris rata-rata Excel MFEP)
    n_alt = len(raw_rows)
    avg_e: dict[str, float] = {}
    avg_we: dict[str, float] = {}
    for criterion in payload.criteria:
        c_code = criterion.code
        avg_e[c_code] = round(
            sum(r["factor_eval_raw"][c_code] for r in raw_rows) / n_alt, 4
        )
        avg_we[c_code] = round(
            sum(r["weighted_eval_raw"][c_code] for r in raw_rows) / n_alt, 4
        )
    avg_twe = round(sum(r["twe_raw"] for r in raw_rows) / n_alt, 4)

    return MfepCalculationResponse(
        total_weight=round(total_weight, 4),
        results=results,
        averages=CriteriaAverages(
            factor_evaluation=avg_e,
            weighted_evaluation=avg_we,
            twe=avg_twe,
        ),
    )
