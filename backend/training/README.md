# Phase 2 — MedGemma fine-tuning & calibration (scaffold)

These scripts are the **documented path** for improving the model reasoning provider. Training
needs a **GPU** (MedGemma 1.5 4B-it, QLoRA on ~16 GB), so it does **not** run on the CPU dev laptop —
but the calibration fitter (`calibrate_temperature.py`) does, and is useful today.

> ⚠️ MedGemma ships under **HAI-DEF** terms (not Apache/MIT). Accept the license on Hugging Face
> before downloading weights. MedGemma is a *starting point for development* and must be validated;
> its outputs are not intended to directly inform diagnosis or patient management.

## Workflow

1. **Build an instruction dataset** — each example maps structured, de-identified abnormal findings
   → the target JSON (differentials + summaries) in the exact schema the `VllmProvider` parses.
   Reuse `app/services/reasoning/prompt.py::build_messages` so train/inference prompts match.
   Store as JSONL: `{"messages": [...], "completion": "<target JSON string>"}`.

2. **LoRA/QLoRA fine-tune** — `python -m training.lora_finetune --data data/train.jsonl` (GPU).
   Produces LoRA adapters; serve the merged model (or adapters) with vLLM, then set
   `MEDIAI_REASONING_BACKEND=vllm`.

3. **Calibrate confidence** — collect (predicted_confidence, was_correct) pairs on a validation set,
   then `python -m training.calibrate_temperature --data data/calib.jsonl`. It fits a single
   temperature `T` (Guo et al., 2017). Set `MEDIAI_REASONING_TEMPERATURE=<T>` so
   `Calibrator` applies it at inference.

4. **Evaluate** — compare the fine-tuned model provider against the heuristic baseline on a held-out
   labeled set (differential precision/recall, calibration error). The model must *beat* the
   transparent baseline to justify the GPU cost.

## Files

- `lora_finetune.py` — QLoRA SFT of MedGemma (transformers + peft + trl + bitsandbytes). GPU-only.
- `calibrate_temperature.py` — temperature-scaling fitter. **Runs on CPU** (stdlib only).
- `data/` — put your JSONL datasets here (git-ignored; never commit PHI).

## Safety

Train only on **synthetic / de-identified** data. Keep the abstention behavior — the model must be
able to output an empty differential list. Never train it to fabricate values or assert definitive
diagnoses.
