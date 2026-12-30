"""Command-line wrapper (provided). Exit code 1 blocks a CI job.
Usage: python build/b4_release_gate/run_gate.py data/eval_v1_3.csv data/eval_v1_4.csv data/must_pass_cases.csv v1_4_output
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import release_gate as rg

old, new, mp, col = sys.argv[1:5]
res = rg.gate(rg.load_rows(old), rg.load_rows(new), rg.load_rows(mp), col)
print("RELEASE GATE:", "PASSED" if res["passed"] else "BLOCKED")
for r in res["reasons"]:
    print(" -", r)
sys.exit(0 if res["passed"] else 1)
