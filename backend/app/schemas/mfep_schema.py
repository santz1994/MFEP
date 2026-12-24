from typing import Literal, Union
from pydantic import BaseModel, Field, field_validator, model_validator

SubcriterionDirection = Literal["benefit", "inversi"]

WEIGHT_TOLERANCE = 1e-4


class SubcriterionSchema(BaseModel):
    code: str = Field(..., min_length=1, description="Kode subkriteria, misal C1.1")
    name: str = Field(..., min_length=1, description="Nama subkriteria")
    direction: SubcriterionDirection = Field(
        default="benefit",
        description="Arah indikator: 'benefit' atau 'inversi' (cost yang sudah diinversi ke skala 1-5)",
    )
    description: str = Field(default="", description="Keterangan singkat subkriteria")


class CriterionInput(BaseModel):
    code: str = Field(..., min_length=1, description="Kode kriteria utama, misal C1")
    name: str = Field(..., min_length=1, description="Nama kriteria utama")
    weight: float = Field(..., gt=0.0, le=1.0, description="Bobot faktor W (0 < W <= 1)")
    subcriteria: list[Union[str, SubcriterionSchema]] = Field(
        ...,
        min_length=1,
        description="Daftar kode subkriteria atau objek subkriteria milik kriteria ini",
    )

    def subcriterion_codes(self) -> list[str]:
        return [
            item.code if isinstance(item, SubcriterionSchema) else item
            for item in self.subcriteria
        ]


class AlternativeInput(BaseModel):
    code: str = Field(..., min_length=1, description="Kode alternatif, misal A1")
    name: str = Field(..., min_length=1, description="Nama alternatif kafe")
    scores: dict[str, int] = Field(
        ...,
        min_length=1,
        description="Skor evaluasi per subkriteria (skala integer 1-5)",
    )

    @field_validator("scores")
    @classmethod
    def validate_scores_range(cls, value: dict[str, int]) -> dict[str, int]:
        for sub_code, score in value.items():
            if isinstance(score, bool) or not isinstance(score, int):
                raise ValueError(
                    f"Skor untuk subkriteria '{sub_code}' harus berupa bilangan bulat 1-5."
                )
            if score < 1 or score > 5:
                raise ValueError(
                    f"Skor untuk subkriteria '{sub_code}' harus berada dalam rentang 1 sampai 5 (diterima: {score})."
                )
        return value


ReportType = Literal["executive", "operational"]


class MfepCalculationRequest(BaseModel):
    title: str = Field(
        default="SPK Metode MFEP (Multi-Factor Evaluation Process)",
        description="Judul studi kasus untuk ditampilkan pada laporan ekspor",
    )
    report_type: ReportType = Field(
        default="operational",
        description="Jenis laporan PDF: 'executive' (ringkas 1 halaman) atau 'operational' (lengkap & audit)",
    )
    criteria: list[CriterionInput] = Field(..., min_length=1)
    alternatives: list[AlternativeInput] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_weights_and_scores(self) -> "MfepCalculationRequest":
        total_weight = sum(c.weight for c in self.criteria)
        if abs(total_weight - 1.0) > WEIGHT_TOLERANCE:
            raise ValueError(
                f"Total bobot kriteria (ΣW) harus sama dengan 1.00 (saat ini: {total_weight:.4f})."
            )

        criterion_codes = [c.code for c in self.criteria]
        if len(criterion_codes) != len(set(criterion_codes)):
            raise ValueError("Kode kriteria tidak boleh duplikat.")

        alternative_codes = [a.code for a in self.alternatives]
        if len(alternative_codes) != len(set(alternative_codes)):
            raise ValueError("Kode alternatif tidak boleh duplikat.")

        required_subcriteria: list[str] = []
        for criterion in self.criteria:
            codes = criterion.subcriterion_codes()
            required_subcriteria.extend(codes)

        if len(required_subcriteria) != len(set(required_subcriteria)):
            raise ValueError("Kode subkriteria tidak boleh duplikat.")

        for alt in self.alternatives:
            missing = [code for code in required_subcriteria if code not in alt.scores]
            if missing:
                raise ValueError(
                    f"Alternatif '{alt.code}' ({alt.name}) belum memiliki skor untuk subkriteria: {', '.join(missing)}."
                )

        return self


class AlternativeResult(BaseModel):
    code: str
    name: str
    factor_evaluation: dict[str, float] = Field(
        ..., description="Nilai Evaluasi Faktor (E) per kriteria utama (rata-rata subkriteria)"
    )
    weighted_evaluation: dict[str, float] = Field(
        ..., description="Nilai Weighted Evaluation (WE = W * E) per kriteria utama"
    )
    twe: float = Field(..., description="Total Weighted Evaluation (TWE = sum(WE))")
    rank: int = Field(..., ge=1, description="Peringkat alternatif (1 = terbaik)")
    status: str = Field(..., description="Status rekomendasi berdasarkan peringkat")


class CriteriaAverages(BaseModel):
    factor_evaluation: dict[str, float]
    weighted_evaluation: dict[str, float]
    twe: float


class MfepCalculationResponse(BaseModel):
    total_weight: float
    results: list[AlternativeResult]
    averages: CriteriaAverages


class ParameterRubricItem(BaseModel):
    code: str
    criterion_code: str
    criterion_name: str
    subcriterion_name: str
    direction: SubcriterionDirection
    scale_1: str
    scale_2: str
    scale_3: str
    scale_4: str
    scale_5: str


class PresetCriterion(BaseModel):
    code: str
    name: str
    weight: float
    description: str
    subcriteria: list[SubcriterionSchema]


class MfepPresetResponse(BaseModel):
    title: str
    description: str
    criteria: list[PresetCriterion]
    alternatives: list[AlternativeInput]
    parameter_rubric: list[ParameterRubricItem]
