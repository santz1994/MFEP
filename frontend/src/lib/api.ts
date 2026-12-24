import {
  MfepCalculationRequest,
  MfepCalculationResponse,
  MfepPresetResponse,
} from "@/types/mfep";

function normalizeApiBaseUrl(raw?: string): string {
  const trimmed = raw?.trim().replace(/\/+$/, "");
  if (!trimmed) {
    return "http://localhost:8000";
  }
  if (/^https?:\/\//i.test(trimmed)) {
    return trimmed;
  }
  if (/^(localhost|127\.0\.0\.1)(:\d+)?$/i.test(trimmed)) {
    return `http://${trimmed}`;
  }
  // Render fromService (property: host) mengembalikan slug tanpa .onrender.com
  if (!trimmed.includes(".")) {
    return `https://${trimmed}.onrender.com`;
  }
  return `https://${trimmed}`;
}

export const API_BASE_URL = normalizeApiBaseUrl(
  process.env.NEXT_PUBLIC_API_URL
);

async function safeFetch(url: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(url, init);
  } catch (err) {
    const reason = err instanceof Error ? err.message : "Network error";
    throw new Error(
      `Tidak dapat terhubung ke backend (${API_BASE_URL}): ${reason}. Pastikan service mfep-backend di Render sudah berstatus Live.`
    );
  }
}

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
  const response = await safeFetch(`${API_BASE_URL}/api/mfep/preset`, {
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
  const response = await safeFetch(`${API_BASE_URL}/api/mfep/calculate`, {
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
  const response = await safeFetch(`${API_BASE_URL}/api/mfep/export/xlsx`, {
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

export async function exportMfepPdf(
  payload: MfepCalculationRequest
): Promise<Blob> {
  const response = await safeFetch(`${API_BASE_URL}/api/mfep/export/pdf`, {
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
