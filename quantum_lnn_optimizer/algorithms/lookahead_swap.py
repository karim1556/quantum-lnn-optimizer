"""
LNN Mapping algorithms — paper Section III-B.

optimize_circuit           : greedy baseline (direct slide, no look-ahead)
lookahead_optimize_circuit : Impact-Factor look-ahead (paper method)

Key design decisions
--------------------
* O(1) qubit-position lookup via pos dict.
* Progress constraint: only swaps that strictly reduce the current
  gate's NNC are evaluated.  This guarantees convergence (no infinite
  loops where look-ahead oscillates qubit positions).
* Adaptive depth = min(depth, 300 // n_qubits).
"""

from src.circuit import Gate, Circuit


# ── helpers ────────────────────────────────────────────────────────────────────

def _make_pos(order):
    return {q: i for i, q in enumerate(order)}

def _nnc(ci, ti):
    return max(0, abs(ci - ti) - 1)

def _swap_ip(order, pos, si, sj):
    """Swap positions si/sj in-place, keeping pos dict in sync."""
    qi, qj = order[si], order[sj]
    order[si], order[sj] = qj, qi
    pos[qi], pos[qj] = sj, si

def _lah_cost(gates, pos, start, depth):
    """Sum NNC for the next `depth` gates starting at `start`."""
    cost = 0
    for k in range(start, min(len(gates), start + depth)):
        g = gates[k]
        ti = pos.get(g.target)
        if ti is None:
            continue
        for c in g.controls:
            ci = pos.get(c)
            if ci is not None:
                cost += _nnc(ci, ti)
    return cost

def _progress_candidates(pos, ci, ti, n):
    """Return adjacent swaps that strictly reduce the current gate's NNC.

    Considers all adjacent pairs near ci and ti.  Only keeps those where
    the resulting positions give _nnc(new_ci, new_ti) < _nnc(ci, ti).
    Falls back to the single direct-slide swap if none qualify.
    """
    cur_nnc = _nnc(ci, ti)
    cands = set()
    for si in range(max(0, min(ci, ti) - 1), min(n - 1, max(ci, ti) + 1)):
        sj = si + 1
        # work out what ci and ti would be after this swap
        nci = sj if si == ci else (si if sj == ci else ci)
        nti = sj if si == ti else (si if sj == ti else ti)
        if _nnc(nci, nti) < cur_nnc:
            cands.add((si, sj))
    if not cands:
        # guaranteed-progress fallback: direct slide
        cands.add((ci, ci + 1) if ci < ti else (ci - 1, ci))
    return cands


# ── greedy baseline ────────────────────────────────────────────────────────────

def optimize_circuit(circuit, order):
    """Greedy: slide each control one step directly toward its target.
    Returns (mapped_circuit, swap_count, final_order).
    """
    swaps, new_gates = 0, []
    cur = order[:]
    pos = _make_pos(cur)

    for g in circuit.gates:
        if not g.controls:
            new_gates.append(g)
            continue
        for c in g.controls:
            ci = pos.get(c)
            ti = pos.get(g.target)
            if ci is None or ti is None:
                continue
            while _nnc(ci, ti) > 0:
                si, sj = (ci, ci + 1) if ci < ti else (ci - 1, ci)
                new_gates.append(Gate("swap", [cur[si]], cur[sj]))
                _swap_ip(cur, pos, si, sj)
                swaps += 1
                ci, ti = pos[c], pos[g.target]
        new_gates.append(g)

    return Circuit(circuit.qubits[:], new_gates), swaps, cur


# ── look-ahead optimizer (paper Section III-B) ────────────────────────────────

def lookahead_optimize_circuit(circuit, order, depth=5):
    """Impact-Factor look-ahead with progress-guaranteed swap selection.

    For each swap, only candidates that reduce the current gate's NNC
    are evaluated (progress constraint → guaranteed termination).
    Among those, the one with minimum Impact Factor is chosen:

        IF = lookahead_cost(after_swap) − lookahead_cost(before_swap)

    Returns (mapped_circuit, swap_count, final_order).
    """
    gates = circuit.gates
    n     = len(order)
    d     = max(1, min(depth, 300 // max(n, 1)))   # adaptive depth

    swaps, new_gates = 0, []
    cur = order[:]
    pos = _make_pos(cur)

    for i, g in enumerate(gates):
        if not g.controls:
            new_gates.append(g)
            continue
        for c in g.controls:
            ci = pos.get(c)
            ti = pos.get(g.target)
            if ci is None or ti is None:
                continue
            while _nnc(ci, ti) > 0:
                base     = _lah_cost(gates, pos, i + 1, d)
                best_sw  = None
                best_if  = float("inf")

                for si, sj in _progress_candidates(pos, ci, ti, n):
                    _swap_ip(cur, pos, si, sj)
                    if_val = _lah_cost(gates, pos, i + 1, d) - base
                    _swap_ip(cur, pos, si, sj)          # undo
                    if if_val < best_if:
                        best_if, best_sw = if_val, (si, sj)

                if best_sw is None:                     # safety fallback
                    best_sw = (ci, ci + 1) if ci < ti else (ci - 1, ci)

                new_gates.append(Gate("swap", [cur[best_sw[0]]], cur[best_sw[1]]))
                _swap_ip(cur, pos, best_sw[0], best_sw[1])
                swaps += 1
                ci, ti = pos[c], pos[g.target]
        new_gates.append(g)

    return Circuit(circuit.qubits[:], new_gates), swaps, cur
