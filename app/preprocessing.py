"""Turns a job posting into the single text the model reads.

This is exactly the input format used in Milestone 2 (notebook cell 3b, functions
build_text and clean_text), so the model sees the same kind of text in training and in
the app. It is shared by training/train.py and app/model_service.py.
"""
import html
import re

# Order of the fields in the input text (most useful first, because inputs are cut at 512 tokens)
SHORT_FIELDS = [
    ("title", "Title"), ("location", "Location"), ("department", "Department"),
    ("salary_range", "Salary"), ("employment_type", "Employment type"),
    ("required_experience", "Experience"), ("required_education", "Education"),
    ("industry", "Industry"), ("function", "Function"),
]
FLAG_FIELDS = [("telecommuting", "Remote"), ("has_company_logo", "Company logo"),
               ("has_questions", "Screening questions")]
LONG_FIELDS = [("company_profile", "Company"), ("description", "Description"),
               ("requirements", "Requirements"), ("benefits", "Benefits")]

TEXT_FIELDS = [f for f, _ in LONG_FIELDS]          # fields used by the "Why?" explanation
ALL_FIELDS = [f for f, _ in SHORT_FIELDS + LONG_FIELDS]
FLAGS = [f for f, _ in FLAG_FIELDS]


def _present(value) -> bool:
    if value is None:
        return False
    if isinstance(value, float) and value != value:  # NaN from pandas
        return False
    return str(value).strip() != ""


def _is_yes(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes"}
    return value == 1  # 1, 1.0 and True


def clean_text(t: str) -> str:
    t = html.unescape(t)
    t = re.sub(r"<[^>]+>", " ", t)                    # HTML tags
    t = re.sub(r"#URL_[^#\s]*#", " [URL] ", t)        # anonymized placeholders
    t = re.sub(r"#EMAIL_[^#\s]*#", " [EMAIL] ", t)
    t = re.sub(r"#PHONE_[^#\s]*#", " [PHONE] ", t)
    return re.sub(r"\s+", " ", t).strip()             # whitespace


def build_input_text(posting: dict) -> str:
    parts = []
    for col, label in SHORT_FIELDS:                   # title + short structured fields
        v = posting.get(col)
        if _present(v):
            parts.append(f"{label}: {v}")
    parts.append(" | ".join(f"{label}: {'yes' if _is_yes(posting.get(col)) else 'no'}"
                            for col, label in FLAG_FIELDS))
    for col, label in LONG_FIELDS:                    # long free-text fields
        v = posting.get(col)
        if _present(v):
            parts.append(f"{label}: {v}")
    return clean_text(" . ".join(parts))
