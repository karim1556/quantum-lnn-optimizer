import pandas as pd
from runner.experiment import run_experiment

LOOKAHEAD_DEPTH = 5   # window size used in the paper

print("\n" + "=" * 90)
print(" QFT Benchmarks")
print("=" * 90)
df1 = run_experiment("benchmarks/QFT", lookahead_depth=LOOKAHEAD_DEPTH)

print("\n" + "=" * 90)
print(" RevLib Benchmarks")
print("=" * 90)
df2 = run_experiment("benchmarks/revlib_decomposed", lookahead_depth=LOOKAHEAD_DEPTH)

print("\n" + "=" * 90)
print(" Shor Benchmarks")
print("=" * 90)
df3 = run_experiment("benchmarks/Shor-revised", lookahead_depth=LOOKAHEAD_DEPTH)

df = pd.concat([df1, df2, df3], ignore_index=True)
df.to_csv("results/benchmark_results.csv", index=False)

print("\n" + "=" * 90)
print(" SUMMARY – mean swap-reduction vs baseline")
print("=" * 90)
summary = df.groupby(df["circuit"].apply(
    lambda n: "QFT" if n.startswith("QFT")
    else ("Shor" if n.startswith("Shor") else "RevLib")
))[["glob_improve_pct", "hybr_improve_pct"]].mean().round(1)
summary.columns = ["Global (%) ↓", "Hybrid (%) ↓"]
print(summary.to_string())
print("\nFull results saved → results/benchmark_results.csv")
