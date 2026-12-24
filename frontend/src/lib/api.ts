import {
  MfepCalculationRequest,
  MfepCalculationResponse,
  MfepPresetResponse,
} from "@/types/mfep";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") ||
  "http://localhost:8000";

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail
        .map((err: { msg?: string }) => err.msg || "Input tidak valid")
        .join("; ");
    }
  } catch {
    // Abaikan jika bukan JSON
  }
  return `Permintaan gagal dengan status HTTP ${response.status}`;
}

export async function fetchMfepPreset(): Promise<MfepPresetResponse> {
  const response = await fetch(`${API_BASE_URL}/api/mfep/preset`, {
    method: "GET",
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }

  return response.json();
}

export async function calculateMfep(
  payload: MfepCalculationRequest
): Promise<MfepCalculationResponse> {
  const response = await fetch(`${API_BASE_URL}/api/mfep/calculate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }

  return response.json();
}

export async function exportMfepExcel(
  payload: MfepCalculationRequest
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/api/mfep/export/xlsx`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }

  return response.blob();
}
