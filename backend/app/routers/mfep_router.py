from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.data.preset_kafe import get_preset_kafe
from app.schemas.mfep_schema import (
    MfepCalculationRequest,
    MfepCalculationResponse,
    MfepPresetResponse,
)
from app.services.excel_exporter import export_mfep_to_xlsx
from app.services.mfep_engine import calculate_mfep
from app.services.pdf_exporter import export_mfep_to_pdf

router = APIRouter(prefix="/api", tags=["MFEP"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/mfep/preset", response_model=MfepPresetResponse)
def get_mfep_preset() -> MfepPresetResponse:
    return get_preset_kafe()


@router.post("/mfep/calculate", response_model=MfepCalculationResponse)
def calculate_mfep_endpoint(
    payload: MfepCalculationRequest,
) -> MfepCalculationResponse:
    return calculate_mfep(payload)


@router.post("/mfep/export/xlsx")
def export_mfep_xlsx_endpoint(payload: MfepCalculationRequest) -> StreamingResponse:
    calculation = calculate_mfep(payload)
    excel_stream = export_mfep_to_xlsx(payload, calculation)

    return StreamingResponse(
        excel_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="SPK_MFEP_Hasil.xlsx"'
        },
    )


@router.post("/mfep/export/pdf")
def export_mfep_pdf_endpoint(payload: MfepCalculationRequest) -> StreamingResponse:
    calculation = calculate_mfep(payload)
    pdf_stream = export_mfep_to_pdf(payload, calculation)
    filename = (
        "Laporan_Eksekutif_SPK_MFEP.pdf"
        if payload.report_type == "executive"
        else "Laporan_Operasional_SPK_MFEP.pdf"
    )

    return StreamingResponse(
        pdf_stream,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
