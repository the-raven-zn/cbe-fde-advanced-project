"""Compare models per task (provided). Usage: python tools/compare_models.py
Prints accuracy per task and model, the weakest language slice (4+ cases) and the monthly cost."""
import csv
from collections import defaultdict

cases = list(csv.DictReader(open("data/model_comparison_cases.csv", encoding="utf-8")))
prices = {r["task_id"]: r for r in csv.DictReader(open("data/model_prices.csv", encoding="utf-8"))}
MODELS = {"large": ("large_correct", "large_usd_per_1000"), "mid": ("mid_new_correct", "mid_new_usd_per_1000"), "small": ("small_correct", "small_usd_per_1000")}
by = defaultdict(list)
for c in cases:
    by[c["task_id"]].append(c)
for tid, cs in by.items():
    p = prices[tid]
    print(f"\n{tid} {cs[0]['task']}  (n={len(cs)}, {p['monthly_volume_cases']} cases/month)")
    for m, (col, pc) in MODELS.items():
        acc = sum(int(c[col]) for c in cs) / len(cs)
        langs = defaultdict(list)
        for c in cs:
            langs[c["language"]].append(int(c[col]))
        slices = {l: sum(v) / len(v) for l, v in langs.items() if len(v) >= 4}
        worst = min(slices.items(), key=lambda x: x[1]) if slices else ("-", 1)
        cost = float(p["monthly_volume_cases"]) * float(p[pc]) / 1000
        print(f"  {m:5s} accuracy {acc:6.1%}  weakest slice {worst[0]} {worst[1]:.0%}  cost/month USD {cost:,.0f}")
