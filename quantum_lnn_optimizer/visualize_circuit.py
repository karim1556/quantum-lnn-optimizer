"""
Visualize a single quantum circuit before and after LNN mapping.

Produces three figures saved to results/:
  Fig A – Circuit before mapping  (Qiskit diagram)
  Fig B – Circuit after LNN mapping  (Qiskit diagram with swaps highlighted)
  Fig C – Qubit interaction graph (NetworkX)

Run from the project folder:
    python3 visualize_circuit.py [path/to/circuit.txt]

Default circuit: benchmarks/QFT/QFT5.txt
"""

import sys
import os
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx

from qiskit import QuantumCircuit

from src.parser import parse_revlib
from src.circuit import Gate
from algorithms.global_reorder import global_reorder
from algorithms.lookahead_swap import optimize_circuit

SAVE_DIR = "results"
os.makedirs(SAVE_DIR, exist_ok=True)

# ── Config ────────────────────────────────────────────────────────────────────
circuit_path = sys.argv[1] if len(sys.argv) > 1 else "benchmarks/QFT/QFT5.txt"
circuit_name = os.path.splitext(os.path.basename(circuit_path))[0]
print(f"Visualizing: {circuit_path}")

# ── Parse ─────────────────────────────────────────────────────────────────────
circuit = parse_revlib(circuit_path)
qubits  = circuit.qubits
q_index = {q: i for i, q in enumerate(qubits)}
n       = len(qubits)


# ── Helper: build Qiskit QuantumCircuit from parsed gates ────────────────────
def to_qiskit(gates, index, n_qubits, highlight_swaps=False):
    qc = QuantumCircuit(n_qubits)
    qc.name = ""

    for g in gates:
        name = g.name.lower()
        tgt  = index.get(g.target)
        if tgt is None:
            continue

        if name == "swap":
            ctl = index.get(g.controls[0]) if g.controls else None
            if ctl is not None:
                qc.swap(ctl, tgt)

        elif len(g.controls) == 0 or name.startswith("t1"):
            qc.x(tgt)

        elif len(g.controls) == 1:
            ctl = index.get(g.controls[0])
            if ctl is not None:
                qc.cx(ctl, tgt)

        elif len(g.controls) == 2:
            c0 = index.get(g.controls[0])
            c1 = index.get(g.controls[1])
            if c0 is not None and c1 is not None:
                qc.ccx(c0, c1, tgt)

        else:
            # Multi-control: apply as MCX
            controls = [index.get(c) for c in g.controls if index.get(c) is not None]
            if controls:
                qc.mcx(controls, tgt)

    return qc


# ── Figure A – Before mapping ─────────────────────────────────────────────────
# Cap at 60 gates so diagram fits on screen
gate_limit  = min(60, len(circuit.gates))
qc_before   = to_qiskit(circuit.gates[:gate_limit], q_index, n)
qc_before.name = f"{circuit_name} – Before LNN Mapping (first {gate_limit} gates)"

fig_a = qc_before.draw(
    "mpl",
    style={"backgroundcolor": "#1e1e2e", "linecolor": "#cdd6f4",
           "textcolor": "#cdd6f4", "gatefacecolor": "#313244",
           "gatetextcolor": "#89dceb", "barrierfacecolor": "#45475a"},
    fold=40,
    plot_barriers=False,
)
fig_a.suptitle(f"{circuit_name}  |  Before LNN Mapping  ({n} qubits, {len(circuit.gates)} gates)",
               color="#cdd6f4", fontsize=12, fontweight="bold",
               y=1.01)
fig_a.savefig(f"{SAVE_DIR}/figA_{circuit_name}_before.png", dpi=150, bbox_inches="tight",
              facecolor="#1e1e2e")
print(f"Saved figA_{circuit_name}_before.png")
plt.close(fig_a)


# ── Run optimizer ──────────────────────────────────────────────────────────────
reordered = global_reorder(circuit)
mapped_circuit, swaps, final_order = optimize_circuit(circuit, reordered)
new_index  = {q: i for i, q in enumerate(reordered)}   # physical layout used by mapper


# ── Figure B – After mapping ──────────────────────────────────────────────────
# Cap gate count to keep diagram readable
mapped_limit = min(80, len(mapped_circuit.gates))
qc_after     = to_qiskit(mapped_circuit.gates[:mapped_limit], new_index, n, highlight_swaps=True)
qc_after.name = ""

fig_b = qc_after.draw(
    "mpl",
    style={"backgroundcolor": "#1e1e2e", "linecolor": "#cdd6f4",
           "textcolor": "#cdd6f4", "gatefacecolor": "#313244",
           "gatetextcolor": "#a6e3a1", "barrierfacecolor": "#45475a"},
    fold=40,
    plot_barriers=False,
)
fig_b.suptitle(
    f"{circuit_name}  |  After LNN Mapping  "
    f"({swaps} swaps inserted, first {mapped_limit} gates shown)",
    color="#cdd6f4", fontsize=12, fontweight="bold", y=1.01
)
fig_b.savefig(f"{SAVE_DIR}/figB_{circuit_name}_after.png", dpi=150, bbox_inches="tight",
              facecolor="#1e1e2e")
print(f"Saved figB_{circuit_name}_after.png")
plt.close(fig_b)


# ── Figure C – Qubit interaction graph ───────────────────────────────────────
G = nx.Graph()
G.add_nodes_from(qubits)

weights: dict[tuple, int] = {}
for g in circuit.gates:
    for c in g.controls:
        edge = tuple(sorted([c, g.target]))
        weights[edge] = weights.get(edge, 0) + 1

for (u, v), w in weights.items():
    G.add_edge(u, v, weight=w)

edge_weights = [G[u][v]["weight"] for u, v in G.edges()]
max_w        = max(edge_weights) if edge_weights else 1
widths       = [1 + 4 * (w / max_w) for w in edge_weights]
edge_colors  = [plt.cm.plasma(0.2 + 0.7 * (w / max_w)) for w in edge_weights]

# Highlight qubits that appear in reordered layout
node_colors = []
for q in G.nodes():
    pos = reordered.index(q) if q in reordered else -1
    node_colors.append(plt.cm.cool(pos / max(n - 1, 1)))

fig_c, ax = plt.subplots(figsize=(8, 6))
fig_c.patch.set_facecolor("#1e1e2e")
ax.set_facecolor("#1e1e2e")

pos = nx.spring_layout(G, seed=42, k=1.5)
nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=600, ax=ax, alpha=0.9)
nx.draw_networkx_labels(G, pos, font_color="white", font_size=9, font_weight="bold", ax=ax)
nx.draw_networkx_edges(G, pos, width=widths, edge_color=edge_colors, ax=ax, alpha=0.85)

# Edge weight labels on heavy edges
heavy = {(u, v): str(d["weight"]) for u, v, d in G.edges(data=True) if d["weight"] > 1}
nx.draw_networkx_edge_labels(G, pos, edge_labels=heavy, font_color="#f38ba8",
                             font_size=7, ax=ax)

ax.set_title(f"{circuit_name}  |  Qubit Interaction Graph\n"
             f"(edge width/color ∝ interaction frequency)",
             color="#cdd6f4", fontsize=13, fontweight="bold", pad=12)
ax.axis("off")

sm = plt.cm.ScalarMappable(cmap=plt.cm.plasma,
                           norm=plt.Normalize(vmin=0, vmax=max_w))
sm.set_array([])
cbar = fig_c.colorbar(sm, ax=ax, fraction=0.03, pad=0.02)
cbar.set_label("Interaction count", color="#cdd6f4", fontsize=9)
cbar.ax.yaxis.set_tick_params(color="#cdd6f4")
plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#cdd6f4")

plt.tight_layout()
fig_c.savefig(f"{SAVE_DIR}/figC_{circuit_name}_interaction_graph.png", dpi=150,
              bbox_inches="tight", facecolor="#1e1e2e")
print(f"Saved figC_{circuit_name}_interaction_graph.png")
plt.close(fig_c)


print(f"\nAll three figures saved to {SAVE_DIR}/")
print(f"  figA_{circuit_name}_before.png")
print(f"  figB_{circuit_name}_after.png")
print(f"  figC_{circuit_name}_interaction_graph.png")
