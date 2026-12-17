"""Train Flan-T5 on the course pairs and save the course model."""

import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
PAIRS = Path(__file__).resolve().parent / "course_qa.jsonl"
BASE = "google/flan-t5-base"
OUT = Path(__file__).resolve().parent / "course-flan"


class Pairs(Dataset):
    def __init__(self, rows, tokenizer):
        self.rows = rows
        self.tokenizer = tokenizer

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        source = self.tokenizer(
            row["prompt"],
            truncation=True,
            max_length=256,
            padding="max_length",
            return_tensors="pt",
        )
        target = self.tokenizer(
            row["answer"],
            truncation=True,
            max_length=64,
            padding="max_length",
            return_tensors="pt",
        )
        labels = target["input_ids"].squeeze(0)
        labels[labels == self.tokenizer.pad_token_id] = -100
        return {
            "input_ids": source["input_ids"].squeeze(0),
            "attention_mask": source["attention_mask"].squeeze(0),
            "labels": labels,
        }


def main():
    rows = [json.loads(line) for line in PAIRS.read_text().splitlines() if line.strip()]
    split = max(1, len(rows) // 10)
    train_rows, check_rows = rows[split:], rows[:split]
    tokenizer = AutoTokenizer.from_pretrained(BASE, local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(BASE, local_files_only=True)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model.to(device)
    loader = DataLoader(Pairs(train_rows, tokenizer), batch_size=4, shuffle=True)
    checker = DataLoader(Pairs(check_rows, tokenizer), batch_size=4)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-5)
    for epoch in range(3):
        model.train()
        total = 0.0
        steps = 0
        for batch in loader:
            batch = {key: value.to(device) for key, value in batch.items()}
            loss = model(**batch).loss
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += float(loss)
            steps += 1
        model.eval()
        held = 0.0
        held_steps = 0
        with torch.no_grad():
            for batch in checker:
                batch = {key: value.to(device) for key, value in batch.items()}
                held += float(model(**batch).loss)
                held_steps += 1
        print(
            f"epoch {epoch + 1} train {total / max(steps, 1):.3f} "
            f"held-out {held / max(held_steps, 1):.3f}"
        )
    model.to("cpu")
    OUT.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(OUT)
    tokenizer.save_pretrained(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
