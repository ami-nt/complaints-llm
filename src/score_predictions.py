import argparse
import glob
import json
import re

import numpy as np
import pandas as pd

FIELDS = ("product", "problem_type", "customer_request", "language")

SYNONYMS = {"kazakh": "kz", "қазақ": "kz", "казахский": "kz", "kk": "kz", "russian": "ru", "русский": "ru",
            "mix": "mixed",
            "broken": "damaged", "damage": "damaged", "wrong": "wrong_item", "delay": "late", "delayed": "late",
            "exchange": "replacement", "none": "unspecified", "unknown_product": "unknown"}


def norm(value):
    v = re.sub(r"[\s\-]+", "_", str(value).strip().lower())
    return SYNONYMS.get(v, v)


def parse_output(text):
    """(JSON dict or None, reply). Valid = the output starts with a JSON object with exactly the 4 keys."""
    t = text.lstrip()
    if t.startswith("```"):                                   # formatting, not content
        t = t.split("\n", 1)[1] if "\n" in t else ""
    try:
        obj, end = json.JSONDecoder().raw_decode(t)
    except json.JSONDecodeError:
        return None, ""
    reply = t[end:].strip().strip("`").strip()
    if not (isinstance(obj, dict) and set(obj) == set(FIELDS)):
        return None, reply
    return obj, reply


def em_per_field(pred_text, gold):
    obj, _ = parse_output(pred_text)
    if obj is None:                                           # invalid JSON -> 0 on all four fields
        return np.zeros(len(FIELDS))
    return np.array([norm(obj[f]) == norm(gold[f]) for f in FIELDS], dtype=float)


def paired_bootstrap(a, b, n_boot=10_000, seed=0):
    d = np.asarray(a, float) - np.asarray(b, float)
    idx = np.random.default_rng(seed).integers(0, len(d), size=(n_boot, len(d)))
    lo, hi = np.percentile(d[idx].mean(axis=1), [2.5, 97.5])
    return d.mean(), lo, hi


def load(path, gold):
    """Predictions of one file, in test-set order, with the matching gold rows."""
    preds = {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        preds[r["id"]] = r["output"]
    rows = [g for g in gold if g["id"] in preds]
    return [preds[g["id"]] for g in rows], rows


def score(path, gold):
    preds, rows = load(path, gold)
    em = np.array([em_per_field(p, g) for p, g in zip(preds, rows)])          # n x 4
    valid = np.array([parse_output(p)[0] is not None for p in preds])
    return em, valid, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="prediction files (wildcards allowed)")
    ap.add_argument("--id", help="trace one test complaint through the scoring")
    ap.add_argument("--compare", nargs=2, metavar=("SETUP_A", "SETUP_B"), help="for example: lora few_shot")
    ap.add_argument("--test", default="data/test/test.csv")
    args = ap.parse_args()
    gold = pd.read_csv(args.test, dtype=str).fillna("").to_dict("records")

    if args.compare:
        per = []
        for setup in args.compare:
            files = sorted(glob.glob(f"results/predictions/test_{setup}_s*.jsonl"))
            ems = [score(f, gold)[0] for f in files]
            per.append(np.mean([e.mean(axis=1) for e in ems], axis=0))         # per complaint, averaged over seeds
            print(f"{setup}: {len(files)} seeds, mean EM {per[-1].mean():.4f}")
        diff, lo, hi = paired_bootstrap(per[0], per[1])
        print(f"{args.compare[0]} minus {args.compare[1]}: {diff:.4f}, 95% CI [{lo:.4f}, {hi:.4f}]  (n = {len(per[0])} complaints)")
        return

    files = sorted(f for pattern in args.files for f in glob.glob(pattern))
    if not files:
        ap.error("give at least one prediction file, or --compare")
    if args.id:
        preds, rows = load(files[0], gold)
        i = [g["id"] for g in rows].index(args.id)
        g, p = rows[i], preds[i]
        obj, reply = parse_output(p)
        print("COMPLAINT:", g["text"], "\n")
        print("MODEL OUTPUT:", p, "\n")
        print("valid JSON:", obj is not None)
        for f, ok in zip(FIELDS, em_per_field(p, g)):
            predicted = norm(obj[f]) if obj else "(invalid JSON)"
            print(f"  {f:17s} gold = {norm(g[f]):20s} predicted = {predicted:20s} {'match' if ok else 'WRONG'}")
        return

    seed_means, fields, valids = [], [], []
    for f in files:
        em, valid, rows = score(f, gold)
        seed_means.append(em.mean()); fields.append(em.mean(axis=0)); valids.append(valid.mean())
        print(f"{f}: mean EM {em.mean():.4f} | " + " | ".join(f"{n} {v:.3f}" for n, v in zip(FIELDS, em.mean(axis=0)))
              + f" | valid JSON {valid.mean():.3f} | n = {len(rows)}")
    if len(files) > 1:
        print(f"\nmean EM over {len(files)} files: {np.mean(seed_means):.3f} ± {np.std(seed_means):.3f} | "
              + " | ".join(f"{n} {v:.3f}" for n, v in zip(FIELDS, np.mean(fields, axis=0)))
              + f" | valid JSON {np.mean(valids):.3f}")


if __name__ == "__main__":
    main()
