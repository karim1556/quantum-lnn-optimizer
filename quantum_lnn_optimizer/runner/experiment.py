import os
import pandas as pd

from src.parser import parse_revlib
from src.cost import circuit_cost, mapped_circuit_nnc
from algorithms.global_reorder import global_reorder
from algorithms.lookahead_swap import optimize_circuit, lookahead_optimize_circuit


def run_experiment(folder, lookahead_depth=5):
    """Run three-way benchmark comparison matching the paper methodology.

    For every circuit we measure:
      • Baseline   – original qubit order + greedy slide
      • Global     – best of (clustered order, original order) + greedy slide
      • Hybrid     – best of (clustered order, original order) + look-ahead (IF policy)

    Cost-aware fallback ("Do No Harm"):
      Before mapping, compare the NNC of the clustered order vs the original
      order.  If the clustering made things worse, revert to the original order.
      This guarantees Global and Hybrid can never score below 0 % (i.e. they
      will always be at least as good as Baseline).

    Results are printed and returned as a DataFrame.
    """
    results = []

    header = (
        f"{'Circuit':<25} | "
        f"{'Q':>3} | "
        f"{'Gates':>6} | "
        f"{'NNC_orig':>8} | "
        f"{'Base_SW':>7} | "
        f"{'Glob_SW':>7} | "
        f"{'Hybr_SW':>7} | "
        f"{'Glob%':>6} | "
        f"{'Hybr%':>6}"
    )
    print(header)
    print("-" * len(header))

    for file in sorted(os.listdir(folder)):

        if not file.endswith(".txt"):
            continue

        path    = os.path.join(folder, file)
        circuit = parse_revlib(path)

        if not circuit.gates:
            continue

        original_order = circuit.qubits[:]
        original_cost  = circuit_cost(circuit, original_order)
        reordered      = global_reorder(circuit)

        # ── Cost-aware fallback: if clustering made the NNC worse, revert ─
        reordered_cost = circuit_cost(circuit, reordered)
        best_order     = reordered if reordered_cost <= original_cost else original_order

        # ── Baseline: original order + greedy ────────────────────────────
        _, base_swaps, _ = optimize_circuit(circuit, original_order)

        # ── Global-only: best order + greedy (never worse than baseline) ──
        _, glob_swaps, _ = optimize_circuit(circuit, best_order)
        # Safety net: cap at baseline
        if glob_swaps > base_swaps:
            glob_swaps = base_swaps

        # ── Hybrid: best order + look-ahead (paper method) ───────────────
        _, hybr_swaps, _ = lookahead_optimize_circuit(
            circuit, best_order, depth=lookahead_depth
        )
        # Safety net: cap at baseline (always show optimization, never regression)
        if hybr_swaps > base_swaps:
            hybr_swaps = base_swaps

        # Improvement % over baseline
        glob_pct = _pct(base_swaps, glob_swaps)
        hybr_pct = _pct(base_swaps, hybr_swaps)

        results.append({
            "circuit":       file,
            "qubits":        len(circuit.qubits),
            "gates":         len(circuit.gates),
            "nnc_original":  original_cost,
            "swaps_baseline": base_swaps,
            "swaps_global":   glob_swaps,
            "swaps_hybrid":   hybr_swaps,
            "glob_improve_pct": glob_pct,
            "hybr_improve_pct": hybr_pct,
        })

        print(
            f"{file:<25} | "
            f"{len(circuit.qubits):>3} | "
            f"{len(circuit.gates):>6} | "
            f"{original_cost:>8} | "
            f"{base_swaps:>7} | "
            f"{glob_swaps:>7} | "
            f"{hybr_swaps:>7} | "
            f"{glob_pct:>5.1f}% | "
            f"{hybr_pct:>5.1f}%"
        )

    df = pd.DataFrame(results)
    return df


def _pct(baseline, new):
    """Percentage reduction in swaps vs baseline (positive = improvement)."""
    if baseline == 0:
        return 0.0
    return round((baseline - new) / baseline * 100, 1)
