// Thin API client. For this portfolio demo it auto-logs-in with the stub demo credentials to
// obtain a short-lived JWT, then attaches it to requests. In a real app the token would come from
// an interactive login / IdP, never from client-side constants.

import type {
  AssistantAnswer,
  ImageAnalysis,
  Modality,
  RagAnswer,
  ReasoningResult,
  ReportResult,
  Sex,
  TrendsResult,
  UploadResponse,
} from "./types";

// Strip any trailing slashes so `${API_BASE}/auth/token` never becomes `//auth/token` (which 404s).
const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(
  /\/+$/,
  "",
);

const DEMO_EMAIL =
  process.env.NEXT_PUBLIC_DEMO_EMAIL || "clinician@example.com";
const DEMO_PASSWORD =
  process.env.NEXT_PUBLIC_DEMO_PASSWORD || "demo-password";

let tokenCache: string | null = null;

async function getToken(): Promise<string> {
  if (tokenCache) return tokenCache;
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/auth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: DEMO_EMAIL, password: DEMO_PASSWORD }),
    });
  } catch {
    throw new Error(
      `Cannot reach the MediAI API at ${API_BASE}. Is the backend running on that address?`,
    );
  }
  if (!res.ok) {
    throw new Error(
      `Sign-in failed (${res.status}) calling ${API_BASE}/auth/token. ` +
        "Check the API is running and NEXT_PUBLIC_API_BASE_URL is correct.",
    );
  }
  const data = await res.json();
  tokenCache = data.access_token as string;
  return tokenCache;
}

export async function uploadReport(
  file: File,
  age?: number,
  sex?: Sex,
  patientId?: string,
): Promise<UploadResponse> {
  const token = await getToken();
  const form = new FormData();
  form.append("file", file);
  if (age !== undefined && !Number.isNaN(age)) form.append("age", String(age));
  if (sex && sex !== "unknown") form.append("sex", sex);
  if (patientId && patientId.trim()) form.append("patient_id", patientId.trim());

  const res = await fetch(`${API_BASE}/reports/upload`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Upload failed (${res.status}): ${detail}`);
  }
  return res.json();
}

export async function getReport(reportId: string): Promise<ReportResult> {
  const token = await getToken();
  const res = await fetch(`${API_BASE}/reports/${reportId}`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Fetch failed (${res.status})`);
  return res.json();
}

export async function getReasoning(reportId: string): Promise<ReasoningResult> {
  const token = await getToken();
  const res = await fetch(`${API_BASE}/reports/${reportId}/reasoning`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Reasoning failed (${res.status})`);
  return res.json();
}

export async function ragQuery(question: string, reportId?: string): Promise<RagAnswer> {
  const token = await getToken();
  const res = await fetch(`${API_BASE}/rag/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ question, report_id: reportId ?? null }),
  });
  if (!res.ok) throw new Error(`Ask failed (${res.status})`);
  return res.json();
}

export async function getTrends(patientId: string): Promise<TrendsResult> {
  const token = await getToken();
  const res = await fetch(`${API_BASE}/patients/${patientId}/trends`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Trends failed (${res.status})`);
  return res.json();
}

export async function assistantAsk(
  question: string,
  reportId?: string,
  patientId?: string,
): Promise<AssistantAnswer> {
  const token = await getToken();
  const res = await fetch(`${API_BASE}/assistant/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({
      question,
      report_id: reportId ?? null,
      patient_id: patientId ?? null,
    }),
  });
  if (!res.ok) throw new Error(`Assistant failed (${res.status})`);
  return res.json();
}

export async function analyzeImage(
  file: File,
  modality: Modality,
  reportId?: string,
): Promise<ImageAnalysis> {
  const token = await getToken();
  const form = new FormData();
  form.append("file", file);
  form.append("modality", modality);
  if (reportId) form.append("report_id", reportId);
  const res = await fetch(`${API_BASE}/images/analyze`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  if (!res.ok) throw new Error(`Image analysis failed (${res.status})`);
  return res.json();
}
