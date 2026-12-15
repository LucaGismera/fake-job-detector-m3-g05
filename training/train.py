"""Train the final model with the best Milestone 2 configuration and export it for Docker.

The data cleaning, split and training loop are the same as in the Milestone 2 notebook
(G05_Milestone2_Real-FakeJobKaggle.ipynb, cells 3b, 3c and the `run` function), so the
final model is one more run of the winning treatment of the Design of Experiments:
learning rate 2e-5, batch size 32 (2 x 16 with gradient accumulation), no class-weighted loss.

Run on a GPU (Google Colab or Kaggle, T4, about 17 minutes) from the project root:
    python training/train.py --data data/fake_job_postings.csv --out model

Output (model/): config.json, model.safetensors, tokenizer files,
inference_config.json (threshold, hyperparameters, test metrics) and metrics.json.
"""
import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (accuracy_score, average_precision_score, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset
from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                          DataCollatorWithPadding, get_linear_schedule_with_warmup)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.preprocessing import build_input_text  # noqa: E402  (same text as Milestone 2)

MIN_CHARS = 30


def prepare_data(raw: pd.DataFrame, split_seed: int):
    """Milestone 2, cells 3b and 3c: build text, remove duplicates, stratified 70/15/15."""
    df = raw.copy()
    df["text"] = [build_input_text(r) for r in raw.to_dict(orient="records")]
    log = [("Raw dataset", len(df), int(df.fraudulent.sum()))]
    df = df.drop_duplicates(subset="text", keep="first")
    log.append(("Removed exact duplicate ads", len(df), int(df.fraudulent.sum())))
    df = df[~(df.groupby("text")["fraudulent"].transform("nunique") > 1)]
    df = df[df["text"].str.len() >= MIN_CHARS].reset_index(drop=True)
    log.append(("After safety checks", len(df), int(df.fraudulent.sum())))
    train, temp = train_test_split(df, test_size=0.30, stratify=df["fraudulent"], random_state=split_seed)
    val, test = train_test_split(temp, test_size=0.50, stratify=temp["fraudulent"], random_state=split_seed)
    return train, val, test, log


class DS(Dataset):
    def __init__(self, d, tok, max_length):
        self.enc = tok(d["text"].tolist(), truncation=True, max_length=max_length)
        self.y = d["fraudulent"].values

    def __len__(self):
        return len(self.y)

    def __getitem__(self, i):
        item = {k: v[i] for k, v in self.enc.items()}
        item["labels"] = int(self.y[i])
        return item


def set_seed(s):
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)


@torch.no_grad()
def evaluate(model, ds, collate, device, threshold):
    model.eval()
    probs, ys = [], []
    for b in DataLoader(ds, batch_size=64, collate_fn=collate):
        b = {k: v.to(device) for k, v in b.items()}
        ys += b.pop("labels").tolist()
        with torch.autocast(device_type=device, dtype=torch.float16, enabled=device == "cuda"):
            probs += torch.softmax(model(**b).logits.float(), -1)[:, 1].tolist()
    preds = [int(p >= threshold) for p in probs]
    return {"f1_fraud": f1_score(ys, preds, pos_label=1),
            "precision_fraud": precision_score(ys, preds, zero_division=0),
            "recall_fraud": recall_score(ys, preds),
            "pr_auc": average_precision_score(ys, probs),
            "accuracy": accuracy_score(ys, preds)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "fake_job_postings.csv"))
    ap.add_argument("--config", default=str(ROOT / "training" / "hyperparameters.json"))
    ap.add_argument("--out", default=str(ROOT / "model"))
    ap.add_argument("--base-model", default=None, help="override base_model (e.g. a local folder)")
    ap.add_argument("--max-train-samples", type=int, default=None, help="only for quick tests")
    args = ap.parse_args()

    hp = {k: v for k, v in json.loads(Path(args.config).read_text()).items() if not k.startswith("_")}
    base = args.base_model or hp["base_model"]
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("Device:", device, torch.cuda.get_device_name(0) if device == "cuda" else "(no GPU: only for tests)")

    train_df, val_df, test_df, log = prepare_data(pd.read_csv(args.data), hp["split_seed"])
    for step in log:
        print("  %-30s rows=%d fraudulent=%d" % step)
    if args.max_train_samples:  # quick test only
        n = args.max_train_samples
        train_df = train_df.sample(min(n, len(train_df)), random_state=0)
        val_df, test_df = val_df.head(n // 4), test_df.head(n // 4)
    print(f"Split: train={len(train_df)} ({train_df.fraudulent.sum()} fraud) | "
          f"val={len(val_df)} ({val_df.fraudulent.sum()}) | test={len(test_df)} ({test_df.fraudulent.sum()})")

    tok = AutoTokenizer.from_pretrained(base)
    collate = DataCollatorWithPadding(tok)
    train_ds, val_ds, test_ds = (DS(d, tok, hp["max_length"]) for d in (train_df, val_df, test_df))

    # ---- the `run` function of Milestone 2 with the winning treatment ----
    set_seed(hp["seed"])
    micro, accum = hp["micro_batch_size"], hp["batch_size"] // hp["micro_batch_size"]
    tl = DataLoader(train_ds, batch_size=micro, shuffle=True, collate_fn=collate)
    model = AutoModelForSequenceClassification.from_pretrained(
        base, num_labels=2, id2label={0: "legitimate", 1: "fraudulent"},
        label2id={"legitimate": 0, "fraudulent": 1}).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=hp["learning_rate"], weight_decay=hp["weight_decay"])
    steps = (len(tl) // accum) * hp["epochs"]
    sch = get_linear_schedule_with_warmup(opt, int(hp["warmup_ratio"] * steps), steps)
    if hp["class_weight"] == "yes":
        n = np.bincount(train_df["fraudulent"])
        w = torch.tensor(len(train_df) / (2 * n), dtype=torch.float)
    else:
        w = torch.ones(2)
    loss_fn = torch.nn.CrossEntropyLoss(weight=w.to(device))
    scaler = torch.amp.GradScaler(device, enabled=device == "cuda")
    t0 = time.time()
    for epoch in range(hp["epochs"]):
        model.train(); opt.zero_grad()
        for i, b in enumerate(tl, 1):
            b = {k: v.to(device) for k, v in b.items()}
            y = b.pop("labels")
            with torch.autocast(device_type=device, dtype=torch.float16, enabled=device == "cuda"):
                loss = loss_fn(model(**b).logits, y) / accum
            scaler.scale(loss).backward()
            if i % accum == 0:
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), hp["max_grad_norm"])
                scaler.step(opt); scaler.update(); sch.step(); opt.zero_grad()
            if i % 100 == 0:
                print(f"  epoch {epoch + 1}/{hp['epochs']} step {i}/{len(tl)} loss {loss.item() * accum:.4f}")
    train_min = round((time.time() - t0) / 60, 1)
    print(f"Training time: {train_min} min")

    thr = hp["decision_threshold"]
    results = {"threshold": thr,
               "validation": evaluate(model, val_ds, collate, device, thr),
               "test": evaluate(model, test_ds, collate, device, thr),
               "split_sizes": {"train": len(train_df), "validation": len(val_df), "test": len(test_df)},
               "train_minutes": train_min}
    print(json.dumps(results, indent=2))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out)
    tok.save_pretrained(out)
    (out / "metrics.json").write_text(json.dumps(results, indent=2))
    (out / "inference_config.json").write_text(json.dumps({
        "base_model": hp["base_model"],
        "model_version": "g05-roberta-" + datetime.now(timezone.utc).strftime("%Y%m%d"),
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "threshold": thr,
        "max_length": hp["max_length"],
        "hyperparameters": {k: hp[k] for k in ("learning_rate", "batch_size", "class_weight", "epochs",
                                                "max_length", "warmup_ratio", "weight_decay", "seed")},
        "test_metrics": {k: round(v, 4) for k, v in results["test"].items()},
    }, indent=2))
    print(f"Model exported to {out.resolve()}")


if __name__ == "__main__":
    main()
