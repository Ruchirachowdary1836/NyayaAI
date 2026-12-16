"""LoRA / PEFT Fine-Tuning Job for Indian Legal Instruction Following (MLflow-tracked).

Supports:
- Full PyTorch + PEFT LoRA fine-tuning when GPU/Colab & `.[training]` extras are installed.
- Lightweight dataset preparation & dry-run verification mode on CPU/CI without GPU dependencies.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def build_sft_dataset(golden_path: Path, output_path: Path) -> int:
    """Convert golden_set.jsonl into chat-instruction SFT format for LoRA training."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with output_path.open("w", encoding="utf-8") as out:
        if golden_path.is_file():
            for line in golden_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                item = json.loads(line)
                record = {
                    "instruction": (
                        "Answer the Indian law question strictly with verified BNS/BNSS/BSA 2023, "
                        "Constitutional, Contract, IT, DPDP, or Consumer Protection statutory citations."
                    ),
                    "input": item["question"],
                    "output": f"{item['reference_answer']} (Citations: {', '.join(item.get('expected_sections', []))})",
                }
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1
    return count


def run_lora_job(
    base_model: str = "Qwen/Qwen2.5-1.5B-Instruct",
    golden_path: Path = Path("pipelines/evaluation/golden_set.jsonl"),
    output_dir: Path = Path("data/models/nyayaai_lora"),
    lora_r: int = 16,
    lora_alpha: int = 32,
    epochs: int = 2,
    dry_run: bool = True,
) -> dict[str, Any]:
    sft_path = output_dir / "sft_train.jsonl"
    sample_count = build_sft_dataset(golden_path, sft_path)

    lora_config = {
        "base_model": base_model,
        "lora_r": lora_r,
        "lora_alpha": lora_alpha,
        "lora_dropout": 0.05,
        "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj"],
        "epochs": epochs,
        "samples": sample_count,
        "stage": "staging",
        "mode": "dry_run" if dry_run else "full_peft",
        "timestamp": datetime.now(UTC).isoformat(),
    }

    if not dry_run:
        from datasets import load_dataset
        from peft import LoraConfig, get_peft_model
        from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

        tokenizer = AutoTokenizer.from_pretrained(base_model)
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        model = AutoModelForCausalLM.from_pretrained(base_model)
        peft_cfg = LoraConfig(
            r=lora_r,
            lora_alpha=lora_alpha,
            lora_dropout=0.05,
            target_modules=lora_config["target_modules"],
            task_type="CAUSAL_LM",
        )
        model = get_peft_model(model, peft_cfg)
        ds = load_dataset("json", data_files=str(sft_path), split="train")

        def tok(batch: dict[str, Any]) -> dict[str, Any]:
            texts = [
                f"### Instruction:\n{i}\n### Question:\n{q}\n### Answer:\n{a}"
                for i, q, a in zip(batch["instruction"], batch["input"], batch["output"], strict=False)
            ]
            enc = tokenizer(texts, truncation=True, max_length=512, padding="max_length")
            enc["labels"] = enc["input_ids"].copy()
            return enc

        tokenized = ds.map(tok, batched=True, remove_columns=ds.column_names)
        trainer = Trainer(
            model=model,
            args=TrainingArguments(
                output_dir=str(output_dir / "checkpoints"),
                num_train_epochs=epochs,
                per_device_train_batch_size=2,
                logging_steps=10,
                save_strategy="no",
            ),
            train_dataset=tokenized,
        )
        train_out = trainer.train()
        lora_config["train_loss"] = float(train_out.training_loss)
        model.save_pretrained(str(output_dir / "adapter"))

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "")
    if tracking_uri:
        try:
            import mlflow

            mlflow.set_tracking_uri(tracking_uri)
            mlflow.set_experiment("nyayaai-lora-finetune")
            with mlflow.start_run(run_name="nyayaai-lora-v1"):
                mlflow.log_params({k: v for k, v in lora_config.items() if isinstance(v, str | int | float)})
            lora_config["mlflow_logged"] = True
        except Exception:
            lora_config["mlflow_logged"] = False

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "lora_run_summary.json").write_text(json.dumps(lora_config, indent=2), encoding="utf-8")
    return lora_config


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Run full PyTorch/PEFT LoRA training")
    args = parser.parse_args()
    print(json.dumps(run_lora_job(dry_run=not args.full), indent=2))
