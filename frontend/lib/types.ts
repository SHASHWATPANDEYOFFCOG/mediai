// Mirrors the FastAPI response schema (app/schemas). Keep in sync with the backend.

export type Flag = "normal" | "low" | "high" | "critical_low" | "critical_high" | "unknown";
export type Sex = "male" | "female" | "unknown";
export type ReportStatus = "processing" | "completed" | "failed";

export interface ReferenceRange {
  low: number | null;
  high: number | null;
  critical_low: number | null;
  critical_high: number | null;
  unit: string;
  sex: Sex;
  age_min: number | null;
  age_max: number | null;
  source: string | null;
}

export interface LabResult {
  analyte: string;
  display_name: string;
  loinc: string | null;
  value: number;
  unit: string;
  original_value: number | null;
  original_unit: string | null;
  flag: Flag;
  reference_range: ReferenceRange | null;
  delta: number | null;
  band_position: number | null;
  confidence: number;
  source_text: string | null;
  notes: string[];
}

export interface PatientContext {
  age: number | null;
  sex: Sex;
  source: string;
}

export interface ParseMeta {
  parser_backend: string;
  n_chars: number;
  n_tables: number;
  reading_order_confidence: number | null;
}

export interface ReportResult {
  report_id: string;
  status: ReportStatus;
  created_at: string;
  patient_id: string | null;
  collected_date: string | null;
  filename: string | null;
  patient: PatientContext;
  parse_meta: ParseMeta | null;
  results: LabResult[];
  n_abnormal: number;
  n_critical: number;
  error: string | null;
  disclaimer: string;
}

export interface UploadResponse {
  report_id: string;
  status: ReportStatus;
  disclaimer: string;
}

// ── Phase 2: reasoning ──────────────────────────────────────────────────────
export type Likelihood = "consider" | "possible" | "likely" | "probable";

export interface Evidence {
  analyte: string;
  display_name: string;
  value: number;
  unit: string;
  flag: Flag;
  relation: string;
  note: string | null;
}

export interface Differential {
  condition: string;
  icd10: string | null;
  likelihood: Likelihood;
  confidence: number;
  urgent: boolean;
  rationale: string;
  evidence: Evidence[];
  next_steps: string | null;
}

export interface ReasoningResult {
  report_id: string;
  provider: string;
  model: string | null;
  abstained: boolean;
  abstain_reason: string | null;
  differentials: Differential[];
  urgent_flags: string[];
  patient_summary: string;
  clinician_summary: string;
  generated_at: string;
  notes: string[];
  disclaimer: string;
}

// ── Phase 3: RAG ────────────────────────────────────────────────────────────
export interface Citation {
  chunk_id: string;
  title: string;
  source: string;
  source_type: string;
  date: string;
  section: string | null;
  url: string | null;
  snippet: string;
  score: number;
}

export interface RagAnswer {
  question: string;
  answer: string;
  abstained: boolean;
  insufficient_evidence: boolean;
  citations: Citation[];
  faithfulness: number;
  retriever: string;
  embedder: string;
  generator: string;
  query_terms: string[];
  generated_at: string;
  notes: string[];
  disclaimer: string;
}

// ── Phase 4: trends + assistant ─────────────────────────────────────────────
export type TrendDirection =
  | "improving"
  | "worsening"
  | "stable"
  | "normal"
  | "unknown";

export interface TrendPoint {
  date: string;
  report_id: string;
  value: number;
  unit: string;
  flag: Flag;
}

export interface AnalyteTrend {
  analyte: string;
  display_name: string;
  unit: string;
  loinc: string | null;
  points: TrendPoint[];
  direction: TrendDirection;
  latest_flag: Flag;
  first_value: number;
  latest_value: number;
  absolute_change: number;
  note: string | null;
}

export interface TrendsResult {
  patient_id: string;
  n_reports: number;
  date_range: string[];
  analytes: AnalyteTrend[];
  summary: string;
  disclaimer: string;
}

export interface ToolCall {
  tool: string;
  args: Record<string, unknown>;
  result_summary: string;
}

export interface AssistantAnswer {
  question: string;
  answer: string;
  intent: string;
  provider: string;
  tool_trace: ToolCall[];
  citations: Citation[];
  abstained: boolean;
  notes: string[];
  generated_at: string;
  disclaimer: string;
}

// ── Phase 5: imaging ────────────────────────────────────────────────────────
export type Modality = "chest_xray" | "ecg" | "ct" | "mri" | "other" | "unknown";

export interface ImageQuality {
  format: string | null;
  width: number | null;
  height: number | null;
  megapixels: number | null;
  mode: string | null;
  mean_brightness: number | null;
  contrast: number | null;
  sharpness: number | null;
  is_grayscale: boolean | null;
  notes: string[];
}

export interface ImageFinding {
  label: string;
  confidence: number;
  description: string | null;
  urgent: boolean;
}

export interface SaliencyMap {
  available: boolean;
  method: string;
  image_data_uri: string | null;
  note: string | null;
}

export interface Fusion {
  report_id: string;
  lab_summary: string;
  joint_summary: string;
}

export interface ImageAnalysis {
  image_id: string;
  filename: string | null;
  modality: Modality;
  provider: string;
  model: string | null;
  abstained: boolean;
  abstain_reason: string | null;
  quality: ImageQuality;
  findings: ImageFinding[];
  saliency: SaliencyMap;
  fusion: Fusion | null;
  summary: string;
  notes: string[];
  generated_at: string;
  disclaimer: string;
}
