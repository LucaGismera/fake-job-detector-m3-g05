"""Loads the fine-tuned RoBERTa model once and serves predictions."""
import json
import os
import re
import threading
import time
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from .preprocessing import TEXT_FIELDS, build_input_text

MODEL_DIR = Path(os.environ.get("MODEL_DIR", Path(__file__).resolve().parent.parent / "model"))


def split_sentences(text: str, max_words: int = 30) -> list[str]:
    """Split a field into short pieces. In this dataset many sentences are glued together
    ("...possible.DUTIES AND..."), so we also split before a capital letter after a period,
    and on bullets; very long pieces are cut into chunks of `max_words` words."""
    pieces = re.split(r"(?<=[.!?;:])\s*(?=[A-Z\[])|\s*[•·§]\s*|\n+", text)
    out = []
    for piece in pieces:
        words = piece.split()
        for i in range(0, len(words), max_words):
            chunk = " ".join(words[i:i + max_words])
            if len(chunk.split()) >= 3:
                out.append(chunk)
    return out


class ModelService:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.model_dir = Path(model_dir)
        self.model = None
        self.tokenizer = None
        self.info: dict = {}
        self.error: str | None = None
        self._lock = threading.Lock()
        torch.set_num_threads(max(1, os.cpu_count() or 1))

    # ---------------------------------------------------------------- loading
    def load(self) -> None:
        try:
            if not (self.model_dir / "config.json").exists():
                raise FileNotFoundError(
                    f"No model found in {self.model_dir}. Copy the fine-tuned model "
                    "folder (config.json, model.safetensors, tokenizer files) there."
                )
            t0 = time.time()
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_dir)
            self.model = AutoModelForSequenceClassification.from_pretrained(self.model_dir)
            self.model.eval()
            cfg_path = self.model_dir / "inference_config.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
            self.info = {
                "base_model": cfg.get("base_model", "roberta-base"),
                "threshold": float(cfg.get("threshold", 0.5)),
                "max_length": int(cfg.get("max_length", 512)),
                "hyperparameters": cfg.get("hyperparameters", {}),
                "test_metrics": cfg.get("test_metrics", {}),
                "trained_at": cfg.get("trained_at"),
                "model_version": cfg.get("model_version", "unknown"),
                "parameters_millions": round(sum(p.numel() for p in self.model.parameters()) / 1e6, 1),
                "load_seconds": round(time.time() - t0, 1),
            }
            self.error = None
        except Exception as exc:  # keep the UI alive and show the reason
            self.model = None
            self.error = str(exc)

    @property
    def ready(self) -> bool:
        return self.model is not None

    # ------------------------------------------------------------- inference
    def _probabilities(self, texts: list[str], batch_size: int = 8) -> list[float]:
        probs: list[float] = []
        with self._lock, torch.inference_mode():
            for i in range(0, len(texts), batch_size):
                enc = self.tokenizer(
                    texts[i : i + batch_size],
                    truncation=True,
                    max_length=self.info["max_length"],
                    padding=True,
                    return_tensors="pt",
                )
                logits = self.model(**enc).logits
                probs.extend(torch.softmax(logits, dim=-1)[:, 1].tolist())
        return probs

    def _decision(self, prob: float) -> dict:
        thr = self.info["threshold"]
        fraud = prob >= thr
        return {
            "fraud_probability": round(prob, 4),
            "threshold": thr,
            "label": "fraudulent" if fraud else "legitimate",
            "action": "Send to moderator" if fraud else "Publish",
        }

    def predict(self, posting: dict) -> dict:
        text = build_input_text(posting)
        t0 = time.time()
        prob = self._probabilities([text])[0]
        n_tokens = len(self.tokenizer(text, truncation=False)["input_ids"])
        out = self._decision(prob)
        out.update({
            "tokens": n_tokens,
            "truncated": n_tokens > self.info["max_length"],
            "inference_ms": int((time.time() - t0) * 1000),
        })
        return out

    def predict_many(self, postings: list[dict]) -> list[dict]:
        texts = [build_input_text(p) for p in postings]
        return [self._decision(p) for p in self._probabilities(texts)]

    def explain(self, posting: dict, max_sentences: int = 12) -> dict:
        """Occlusion: remove one sentence at a time and see how the score moves.

        A positive impact means the sentence pushes the ad towards 'fraudulent'.
        Only sentences inside the first `max_length` tokens are tried: the model never
        reads the rest, so removing them could not change the score.
        """
        text = build_input_text(posting)
        base_prob = self._probabilities([text])[0]
        ids = self.tokenizer(text, truncation=True, max_length=self.info["max_length"])["input_ids"]
        visible = self.tokenizer.decode(ids, skip_special_tokens=True)
        visible = " ".join(visible.split())

        candidates = []  # (field, sentence)
        for field in TEXT_FIELDS:
            for sent in split_sentences(str(posting.get(field) or "")):
                if " ".join(sent.split())[:60] in visible:
                    candidates.append((field, sent))
        candidates = candidates[:max_sentences]
        variants = []
        for field, sent in candidates:
            changed = dict(posting)
            changed[field] = " ".join(str(posting.get(field) or "").split()).replace(sent, " ", 1)
            variants.append(build_input_text(changed))
        probs = self._probabilities(variants) if variants else []
        items = [
            {"field": f, "sentence": s, "impact": round(base_prob - p, 4)}
            for (f, s), p in zip(candidates, probs)
        ]
        items.sort(key=lambda x: abs(x["impact"]), reverse=True)
        return {"fraud_probability": round(base_prob, 4), "sentences": items[:8]}


service = ModelService()
