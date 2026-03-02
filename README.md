# Quantum LNN Optimizer

Implementation of **"Linear Nearest Neighbor Realization of Quantum Circuits Using Clustering and Look-ahead Policy"**.

Optimizes quantum circuits for Linear Nearest Neighbor (LNN) architectures, where only adjacent qubits can interact directly, by minimizing the number of SWAP gates required to realize all two-qubit interactions.

---

## Methodology

### Metric — Nearest Neighbour Cost (NNC)

For each gate with a control qubit at position $i$ and a target qubit at position $j$ in the current LNN ordering:

$$\text{NNC}(gate) = |i - j| - 1$$

A gate is LNN-compliant when NNC = 0 (qubits are adjacent). The total circuit cost is the sum of all gate NNCs.

---

### Three-Stage Pipeline

```
Input circuit
      │
      ▼
┌─────────────────────────┐
│  1. Global Reorder      │  ← Agglomerative chain clustering
│     (qubit permutation) │     Seeds highest-degree qubit;
│                         │     greedy O(n²) chain extension
└───────────┬─────────────┘
            │  reordered qubit sequence
            ▼
┌─────────────────────────┐
│  2. LNN Mapping         │  ← SWAP insertion via look-ahead
│     (swap insertion)    │     Impact Factor (IF) policy
│                         │     depth-limited future cost eval
└───────────┬─────────────┘
            │  LNN-compliant mapped circuit
            ▼
┌─────────────────────────┐
│  3. Evaluation          │  ← Count inserted SWAPs
│     (swap count)        │     Compare baseline / global / hybrid
└─────────────────────────┘
```

#### Stage 1 — Global Reorder (`algorithms/global_reorder.py`)

Agglomerative chain clustering:
1. Build a weighted **interaction graph** where each edge weight = number of shared gates between two qubits.
2. **Seed** the chain with the highest-degree qubit.
3. **Greedily extend** by appending the unvisited qubit with maximum interaction weight to the current chain endpoint.
4. The resulting chain becomes the initial LNN qubit order.

This mirrors the approach in Section III-A of the paper.

#### Stage 2 — LNN Mapping (`algorithms/lookahead_swap.py`)

Two mapping strategies are implemented:

| Strategy | Function | Description |
|---|---|---|
| **Greedy (baseline)** | `optimize_circuit` | Directly slides each qubit pair adjacent via nearest-side SWAP sequence |
| **Look-ahead (IF)** | `lookahead_optimize_circuit` | Evaluates candidate SWAPs by their *Impact Factor* on future gates; picks minimum-IF swap |

**Impact Factor (IF):**
For a candidate SWAP at position $k$:

$$\text{IF}(\text{swap}_k) = \sum_{g \in \text{next } d \text{ gates}} \text{NNC}(g,\ \text{order after swap}_k) - \text{NNC}(g,\ \text{current order})$$

A negative IF means the swap helps future gates; the algorithm selects the swap with the most negative IF.

**Convergence guarantee:** Only swaps that strictly reduce the current gate's NNC are evaluated (`_progress_candidates`), preventing oscillation and infinite loops.

---

### Three-Way Comparison

| Label | Global Reorder | Mapping |
|---|---|---|
| **Baseline** | original qubit order | greedy slide |
| **Global** | chain clustering | greedy slide |
| **Hybrid** | chain clustering | IF look-ahead |

---

## Project Structure

```
quantum_lnn_optimizer/
├── src/
│   ├── circuit.py          # Gate / Circuit data models
│   ├── parser.py           # RevLib .txt benchmark parser
│   └── cost.py             # gate_nnc, circuit_cost, mapped_circuit_nnc
│
├── algorithms/
│   ├── global_reorder.py   # Agglomerative chain clustering
│   └── lookahead_swap.py   # Greedy + IF look-ahead LNN mapping
│
├── runner/
│   └── experiment.py       # 3-way benchmark runner (prints aligned table)
│
├── benchmarks/
│   ├── QFT/                # QFT5 – QFT10
│   ├── revlib_decomposed/  # 44 RevLib circuits
│   └── Shor/               # Shor3 – Shor10
│
├── results/
│   ├── benchmark_results.csv
│   ├── fig1_nnc_vs_swaps.png
│   ├── fig2_grouped_swaps_bar.png
│   ├── fig3_swaps_vs_qubits.png
│   ├── fig4_swap_ratio_violin.png
│   ├── fig5_improvement_scatter.png
│   └── fig6_mean_improvement_family.png
│
├── main.py                 # Entry point — runs all 3 benchmark families
├── visualize_results.py    # 6 comparison figures (matplotlib/seaborn)
├── visualize_circuit.py    # Before/after Qiskit circuit diagrams
└── requirements.txt
```

---

## Setup

```bash
cd quantum_lnn_optimizer
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Running

```bash
# Full benchmark (all 58 circuits, 3-way comparison)
python3 main.py

# Regenerate 6 comparison figures
python3 visualize_results.py

# Circuit diagram + interaction graph for a specific circuit
python3 visualize_circuit.py benchmarks/QFT/QFT5.txt
```

---

## Results Summary (58 circuits)

| Family | Circuits | Hybrid improvement vs baseline |
|---|---|---|
| **Shor** | 8 | **~49 %** |
| **RevLib** | 44 | up to **55 %** per circuit |
| **QFT** | 6 | mixed (QFT has natural linear structure) |

The hybrid (clustering + look-ahead) delivers the strongest gains on Shor circuits and irregular RevLib circuits. QFT circuits already have a near-linear interaction pattern, so aggressive re-ordering can increase swap count; the look-ahead still partially recovers the loss.

---

## Generated Figures

| File | Description |
|---|---|
| `fig1_nnc_vs_swaps.png` | Scatter: original NNC vs SWAP count (all 3 methods) |
| `fig2_grouped_swaps_bar.png` | Grouped bar chart: Baseline / Global / Hybrid per circuit |
| `fig3_swaps_vs_qubits.png` | SWAP growth vs qubit count by family |
| `fig4_swap_ratio_violin.png` | Violin distribution of SWAP ratio (swaps/gates) |
| `fig5_improvement_scatter.png` | Glob% vs Hybr% improvement scatter |
| `fig6_mean_improvement_family.png` | Mean improvement per family (bar chart) |

---

## Dependencies

```
pandas
numpy
matplotlib
seaborn
networkx
qiskit
pylatexenc
```
