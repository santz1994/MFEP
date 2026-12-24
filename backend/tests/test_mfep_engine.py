from io import BytesIO
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pydantic import ValidationError

from app.data.preset_kafe import get_preset_kafe
from app.main import app
from app.schemas.mfep_schema import CriterionInput, MfepCalculationRequest
from app.services.mfep_engine import calculate_mfep

client = TestClient(app)


def _build_preset_request() -> MfepCalculationRequest:
    preset = get_preset_kafe()
    criteria = [
        CriterionInput(
            code=c.code,
            name=c.name,
            weight=c.weight,
            subcriteria=[sub.code for sub in c.subcriteria],
        )
        for c in preset.criteria
    ]
    return MfepCalculationRequest(
        criteria=criteria,
        alternatives=preset.alternatives,
    )


def test_preset_mfep_exact_twe_and_ranking() -> None:
    """Verifikasi seluruh 5 nilai TWE presisi dan peringkat sesuai SPK_MFEP_Kafe_Purwakarta.xlsx."""
    request = _build_preset_request()
    response = calculate_mfep(request)

    assert response.total_weight == pytest.approx(1.0, abs=1e-4)
    assert len(response.results) == 5

    expected = {
        "A2": {"name": "Koufee Coffee Shop", "twe": 4.6250, "rank": 1, "status": "Rekomendasi Terbaik"},
        "A3": {"name": "Two Elements Coffee & Kitchen", "twe": 4.2000, "rank": 2, "status": "Alternatif Baik"},
        "A5": {"name": "Pendopo Coffee", "twe": 4.1750, "rank": 3, "status": "Alternatif Baik"},
        "A4": {"name": "Stasiun Kopi Purwakarta", "twe": 3.9125, "rank": 4, "status": "Alternatif Cadangan"},
        "A1": {"name": "Hutan Jati Cafe & Gelato", "twe": 3.4750, "rank": 5, "status": "Alternatif Cadangan"},
    }

    # Pastikan urutan hasil sudah terurut dari Rank 1 ke Rank 5
    assert [r.code for r in response.results] == ["A2", "A3", "A5", "A4", "A1"]

    for item in response.results:
        target = expected[item.code]
        assert item.name == target["name"]
        assert item.twe == pytest.approx(target["twe"], abs=1e-4)
        assert item.rank == target["rank"]
        assert item.status == target["status"]

    # Verifikasi detail E dan WE untuk peringkat 1 (A2 Koufee Coffee Shop)
    a2 = response.results[0]
    assert a2.factor_evaluation == {
        "C1": 4.75,
        "C2": 4.75,
        "C3": 5.0,
        "C4": 4.25,
        "C5": 4.0,
    }
    assert a2.weighted_evaluation == {
        "C1": 1.1875,
        "C2": 0.95,
        "C3": 1.25,
        "C4": 0.6375,
        "C5": 0.6,
    }


def test_weight_sum_not_equal_one_raises_validation_error() -> None:
    """Total bobot != 1.00 wajib ditolak oleh Pydantic v2."""
    preset = get_preset_kafe()
    invalid_criteria = [
        CriterionInput(
            code=c.code,
            name=c.name,
            weight=0.25,  # 5 x 0.25 = 1.25 != 1.00
            subcriteria=[sub.code for sub in c.subcriteria],
        )
        for c in preset.criteria
    ]

    with pytest.raises(ValidationError, match="1.00"):
        MfepCalculationRequest(
            criteria=invalid_criteria,
            alternatives=preset.alternatives,
        )


def test_api_calculate_rejects_invalid_weight_with_422() -> None:
    """Endpoint POST /api/mfep/calculate wajib mengembalikan HTTP 422 jika ΣW != 1.00."""
    preset = get_preset_kafe()
    payload = {
        "criteria": [
            {
                "code": c.code,
                "name": c.name,
                "weight": 0.10,  # 5 x 0.10 = 0.50 != 1.00
                "subcriteria": [sub.code for sub in c.subcriteria],
            }
            for c in preset.criteria
        ],
        "alternatives": [alt.model_dump() for alt in preset.alternatives],
    }

    res = client.post("/api/mfep/calculate", json=payload)
    assert res.status_code == 422


def test_api_score_out_of_range_rejected_with_422() -> None:
    """Skor subkriteria di luar 1-5 wajib ditolak dengan HTTP 422."""
    request = _build_preset_request().model_dump()
    request["alternatives"][0]["scores"]["C1.1"] = 6

    res = client.post("/api/mfep/calculate", json=request)
    assert res.status_code == 422


def test_api_health_preset_calculate_and_export_xlsx() -> None:
    """Verifikasi seluruh endpoint REST API termasuk ekspor Excel .xlsx."""
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    preset_res = client.get("/api/mfep/preset")
    assert preset_res.status_code == 200
    preset_json = preset_res.json()
    assert len(preset_json["criteria"]) == 5
    assert sum(len(c["subcriteria"]) for c in preset_json["criteria"]) == 19
    assert len(preset_json["alternatives"]) == 5
    assert len(preset_json["parameter_rubric"]) == 19

    calc_payload = {
        "criteria": [
            {
                "code": c["code"],
                "name": c["name"],
                "weight": c["weight"],
                "subcriteria": c["subcriteria"],
            }
            for c in preset_json["criteria"]
        ],
        "alternatives": preset_json["alternatives"],
    }

    calc_res = client.post("/api/mfep/calculate", json=calc_payload)
    assert calc_res.status_code == 200
    calc_json = calc_res.json()
    assert calc_json["results"][0]["code"] == "A2"
    assert calc_json["results"][0]["twe"] == pytest.approx(4.6250, abs=1e-4)

    export_res = client.post("/api/mfep/export/xlsx", json=calc_payload)
    assert export_res.status_code == 200
    assert (
        export_res.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    wb = load_workbook(BytesIO(export_res.content))
    assert wb.sheetnames == [
        "Perhitungan MFEP",
        "Penilaian Subkriteria",
        "Parameter Nilai 1-5",
    ]

    pdf_exec_res = client.post(
        "/api/mfep/export/pdf",
        json={
            "title": "SPK Pemilihan Kafe Terbaik di Purwakarta",
            "report_type": "executive",
            **calc_payload,
        },
    )
    assert pdf_exec_res.status_code == 200
    assert pdf_exec_res.headers["content-type"] == "application/pdf"
    assert "Laporan_Eksekutif_SPK_MFEP.pdf" in pdf_exec_res.headers["content-disposition"]
    assert pdf_exec_res.content.startswith(b"%PDF-")
    assert len(pdf_exec_res.content) > 3000

    pdf_ops_res = client.post(
        "/api/mfep/export/pdf",
        json={
            "title": "SPK Pemilihan Kafe Terbaik di Purwakarta",
            "report_type": "operational",
            **calc_payload,
        },
    )
    assert pdf_ops_res.status_code == 200
    assert pdf_ops_res.headers["content-type"] == "application/pdf"
    assert "Laporan_Operasional_SPK_MFEP.pdf" in pdf_ops_res.headers["content-disposition"]
    assert pdf_ops_res.content.startswith(b"%PDF-")
    assert len(pdf_ops_res.content) > 5000
