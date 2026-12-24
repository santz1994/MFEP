import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.mfep_router import router as mfep_router


def _get_cors_origins() -> list[str]:
    raw_origins = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    return origins or ["http://localhost:3000"]


app = FastAPI(
    title="SPK MFEP API — Pemilihan Kafe Terbaik Purwakarta",
    description=(
        "REST API backend untuk Sistem Pendukung Keputusan menggunakan metode "
        "Multi-Factor Evaluation Process (MFEP) murni."
    ),
    version="1.0.0",
)

cors_origins = _get_cors_origins()
allow_all_origins = "*" in cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all_origins else cors_origins,
    allow_credentials=not allow_all_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(mfep_router)
