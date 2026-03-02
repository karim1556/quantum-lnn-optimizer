def build_interaction_matrix(circuit):
    """Build a symmetric interaction-frequency matrix for all qubit pairs."""
    qubits = circuit.qubits
    matrix = {q: {p: 0 for p in qubits} for q in qubits}

    for g in circuit.gates:
        for c in g.controls:
            matrix[c][g.target] += 1
            matrix[g.target][c] += 1

    return matrix


def global_reorder(circuit):
    """Agglomerative chain clustering (paper Section III-A).

    Algorithm:
    1. Build the qubit interaction-frequency matrix.
    2. Seed the chain with the highest-degree qubit.
    3. At each step extend the chain with the neighbour that has the
       highest interaction weight with the *current chain endpoint*.
       Ties are broken by overall interaction degree.
    4. Qubits with no remaining interaction are appended last.

    This places frequently interacting qubits adjacent in the output
    order, which is exactly the Global Reordering step described in the
    paper.  It runs in O(n^2) in the number of qubits and is therefore
    safe for all benchmarks including large RevLib/Shor circuits.
    """
    qubits = circuit.qubits[:]

    if len(qubits) <= 1:
        return qubits

    matrix = build_interaction_matrix(circuit)
    degrees = {q: sum(matrix[q].values()) for q in qubits}

    # Seed: qubit with highest total interaction
    start = max(qubits, key=lambda q: degrees[q])
    ordered = [start]
    remaining = set(qubits) - {start}

    while remaining:
        last = ordered[-1]

        # Best candidate = highest weight edge from chain endpoint
        best_q = max(
            remaining,
            key=lambda r: (matrix[last].get(r, 0), degrees[r])
        )
        ordered.append(best_q)
        remaining.remove(best_q)

    return ordered