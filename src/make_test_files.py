import hashlib
import re
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd

ALLOWED = {
    "language": {"kz", "ru", "mixed"},
    "problem_type": {"damaged", "wrong_item", "late"},
    "product": {"food_grocery", "clothing_shoes", "kids_toys", "electronics", "beauty_health",
                "home_kitchen", "books_stationery", "other", "unknown"},
    "customer_request": {"refund", "replacement", "delivery", "compensation", "cancel",
                         "apology_explanation", "unspecified"},
}
RAW_COLS = ["id", "platform", "app_or_place", "url", "posted_date", "accessed_date", "text"]
LABEL_COLS = ["language", "problem_type", "product", "customer_request", "label_note"]
MIN_DATE = date(2023, 10, 1)
MIN_ROWS = 150

MASKS = [
    (re.compile(r"\S+@\S+\.\w+"), "<EMAIL>"),
    (re.compile(r"https?://\S+|www\.\S+"), "<URL>"),
    (re.compile(r"(?<![<\w])@\w{3,}"), "<USER>"),
    (re.compile(r"(?:\+7|\b8)[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}\b"), "<PHONE>"),
    (re.compile(r"\b\d{6,}\b(?!\s*(?:тг|тенге|₸|tg))"), "<ORDER_ID>"),
]


def parse_date(value):
    value = value.strip().split(" ")[0]
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def shingles(text, n=5):
    t = re.sub(r"\W+", " ", text.lower()).strip()
    return {t[i:i + n] for i in range(max(1, len(t) - n + 1))}


def main(path):
    if path.endswith(".xlsx"):
        df = pd.read_excel(path, sheet_name="label", dtype=str)
    else:
        df = pd.read_csv(path, dtype=str)
    df = df.fillna("").apply(lambda col: col.str.strip())
    df = df[df["text"] != ""].copy()
    for col in ALLOWED:
        df[col] = df[col].str.lower()

    errors, warnings = [], []
    for _, r in df.iterrows():
        for col in ("platform", "url", "posted_date"):
            if not r[col]:
                errors.append(f"{r['id']}: {col} is empty")
        for col, allowed in ALLOWED.items():
            if r[col] not in allowed:
                errors.append(f"{r['id']}: {col} = {r[col]!r} is not an allowed value")
        d = parse_date(r["posted_date"]) if r["posted_date"] else None
        if r["posted_date"] and d is None:
            errors.append(f"{r['id']}: posted_date {r['posted_date']!r} -> write it as YYYY-MM-DD")
        elif d and d < MIN_DATE:
            errors.append(f"{r['id']}: posted {d} is before 1 Oct 2023 -> remove this complaint")
        if len(r["text"].split()) < 4:
            errors.append(f"{r['id']}: text has fewer than 4 words")
    df["posted_date"] = [(parse_date(v) or v) if v else v for v in df["posted_date"]]
    df["posted_date"] = df["posted_date"].astype(str)

    # safety-net masking: report every change so I can check it
    for idx, r in df.iterrows():
        new = r["text"]
        for pattern, tag in MASKS:
            new = pattern.sub(tag, new)
        if new != r["text"]:
            warnings.append(f"{r['id']}: masked automatically -> check it: {new[:80]}")
            df.at[idx, "text"] = new

    # duplicates
    norm = df["text"].map(lambda t: re.sub(r"\W+", " ", t.lower()).strip())
    for key, group in df.groupby(norm):
        if len(group) > 1:
            errors.append(f"exact duplicates: {', '.join(group['id'])} -> keep one")
    sh = [shingles(t) for t in df["text"]]
    ids = list(df["id"])
    for i in range(len(sh)):
        for j in range(i + 1, len(sh)):
            inter = len(sh[i] & sh[j])
            if inter and inter / len(sh[i] | sh[j]) >= 0.8:
                warnings.append(f"near duplicates: {ids[i]} and {ids[j]} -> keep one unless they really differ")

    counts = df["language"].value_counts()
    if len(df) < MIN_ROWS:
        errors.append(f"only {len(df)} complaints, need at least {MIN_ROWS}")
    if counts.get("kz", 0) == 0 or counts.get("ru", 0) == 0:
        errors.append("both Kazakh (kz) and Russian (ru) complaints are required")

    for w in warnings:
        print("WARNING", w)
    if errors:
        for e in errors:
            print("ERROR  ", e)
        print(f"\n{len(errors)} error(s): fix them in the sheet and run again. Nothing was written.")
        sys.exit(1)

    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/test").mkdir(parents=True, exist_ok=True)
    df[RAW_COLS].to_csv("data/raw/test_raw.csv", index=False, encoding="utf-8", lineterminator="\n")
    df[RAW_COLS + LABEL_COLS].to_csv("data/test/test.csv", index=False, encoding="utf-8", lineterminator="\n")

    print(f"\nOK: {len(df)} complaints written to data/raw/test_raw.csv and data/test/test.csv\n")
    for col in ("language", "problem_type", "product", "customer_request"):
        print(col, dict(df[col].value_counts()))
    digest = hashlib.sha256(Path("data/test/test.csv").read_bytes()).hexdigest()
    print(f"\nSHA-256 of data/test/test.csv: {digest}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "labeling.xlsx")
