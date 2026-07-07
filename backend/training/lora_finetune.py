"""QLoRA supervised fine-tuning of MedGemma 1.5 4B-it (GPU-only scaffold).

Trade-off: QLoRA (4-bit base + LoRA adapters) fits a 4B model on a single ~16 GB GPU and trains only
a small adapter — cheap and reversible — at some quality cost vs full fine-tuning. This script is a
starting point; tune hyperparameters and validate before use.

Heavy deps (transformers/peft/trl/bitsandbytes/torch) are imported lazily so the rest of the
backend installs and tests without them. Run on a GPU box:

    pip install torch transformers peft trl bitsandbytes datasets accelerate
    python -m training.lora_finetune --data data/train.jsonl --out out/medgemma-lora
"""

from __future__ import annotations

import argparse
from pathlib import Path

BASE_MODEL = "google/medgemma-1.5-4b-it"


def main() -> None:
    ap = argparse.ArgumentParser(description="QLoRA SFT for MedGemma reasoning")
    ap.add_argument("--data", type=Path, required=True, help="JSONL with 'messages' + 'completion'")
    ap.add_argument("--out", type=Path, default=Path("out/medgemma-lora"))
    ap.add_argument("--base", default=BASE_MODEL)
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-seq", type=int, default=2048)
    args = ap.parse_args()

    # Lazy imports: keep the core backend free of GPU/training deps.
    try:
        import torch
        from datasets import load_dataset
        from peft import LoraConfig
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        from trl import SFTConfig, SFTTrainer
    except ImportError as exc:  # pragma: no cover - GPU-only path
        raise SystemExit(
            "Training deps missing. On a GPU box:\n"
            "  pip install torch transformers peft trl bitsandbytes datasets accelerate\n"
            f"(import error: {exc})"
        ) from exc

    if not torch.cuda.is_available():  # pragma: no cover
        raise SystemExit("No CUDA GPU detected — MedGemma QLoRA training requires a GPU.")

    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForCausalLM.from_pretrained(
        args.base, quantization_config=bnb, device_map="auto", torch_dtype=torch.bfloat16
    )

    lora = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=[
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ],
    )

    dataset = load_dataset("json", data_files=str(args.data), split="train")

    def to_text(example: dict) -> dict:
        # Render chat messages + target completion into a single training string.
        convo = tokenizer.apply_chat_template(
            example["messages"], tokenize=False, add_generation_prompt=True
        )
        return {"text": convo + example["completion"] + tokenizer.eos_token}

    dataset = dataset.map(to_text, remove_columns=dataset.column_names)

    cfg = SFTConfig(
        output_dir=str(args.out),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        max_seq_length=args.max_seq,
        logging_steps=10,
        save_strategy="epoch",
        bf16=True,
        gradient_checkpointing=True,
    )
    trainer = SFTTrainer(model=model, args=cfg, train_dataset=dataset, peft_config=lora)
    trainer.train()
    trainer.save_model(str(args.out))
    print(f"Saved LoRA adapters to {args.out}")


if __name__ == "__main__":
    main()
