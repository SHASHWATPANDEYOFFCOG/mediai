"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import Button from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import { Field, Input, Select } from "@/components/ui/Field";
import { uploadReport } from "@/lib/api";
import type { Sex } from "@/lib/types";

// Upload a report + optional age/sex/patient-id, then navigate to its results page.
export default function UploadForm() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [age, setAge] = useState("");
  const [sex, setSex] = useState<Sex>("unknown");
  const [patientId, setPatientId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Please choose a file to analyze.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const ageNum = age.trim() === "" ? undefined : Number(age);
      const res = await uploadReport(file, ageNum, sex, patientId);
      router.push(`/results/${res.report_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
      setBusy(false);
    }
  }

  return (
    <Card>
      <form onSubmit={onSubmit} className="space-y-5">
        <Field
          label="Patient report"
          htmlFor="file"
          required
          hint="Lab PDF, discharge summary, radiology text, scanned image, or .txt. Synthetic / de-identified data only."
        >
          <input
            id="file"
            type="file"
            accept=".pdf,.txt,.md,.png,.jpg,.jpeg,.tif,.tiff,.docx,.html"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="block w-full rounded-lg border border-slate-300 text-sm text-slate-600 file:mr-4 file:border-0 file:bg-brand-600 file:px-4 file:py-2.5 file:text-sm file:font-medium file:text-white hover:file:bg-brand-700 dark:border-slate-700 dark:text-slate-300"
          />
        </Field>

        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="Age" htmlFor="age" hint="Blank → read from the document.">
            <Input
              id="age"
              type="number"
              min={0}
              max={120}
              value={age}
              onChange={(e) => setAge(e.target.value)}
              placeholder="e.g. 54"
            />
          </Field>
          <Field label="Sex" htmlFor="sex" hint="Selects the right age/sex-adjusted ranges.">
            <Select id="sex" value={sex} onChange={(e) => setSex(e.target.value as Sex)}>
              <option value="unknown">Unspecified</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
            </Select>
          </Field>
        </div>

        <Field
          label="Patient ID"
          htmlFor="patientId"
          hint="Reuse the same ID across uploads (synthetic!) to unlock longitudinal trends."
        >
          <Input
            id="patientId"
            value={patientId}
            onChange={(e) => setPatientId(e.target.value)}
            placeholder="e.g. demo-patient-1"
          />
        </Field>

        {error && (
          <p
            className="rounded-lg bg-red-50 px-3 py-2.5 text-sm text-red-700 dark:bg-red-950/50 dark:text-red-300"
            role="alert"
          >
            {error}
          </p>
        )}

        <Button type="submit" disabled={busy} size="lg" className="w-full">
          {busy ? "Analyzing…" : "Analyze report →"}
        </Button>
      </form>
    </Card>
  );
}
