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
    """Bidirectional agglomerative chain clustering (improved Section III-A).

    Algorithm:
    1. Build the qubit interaction-frequency matrix.
    2. Seed the chain with the highest-degree qubit.
    3. At each step, consider adding the best unvisited qubit to EITHER
       the front (head) OR the back (tail) of the chain — whichever gives
       a higher interaction weight with the respective endpoint.
       Ties are broken by overall interaction degree.
    4. Qubits with no remaining interaction are appended last.

    Bidirectional extension produces a more globally optimal linear order
    than one-sided greedy extension, leading to fewer SWAP gates at the
    mapping stage.  Still runs in O(n^2) in the number of qubits.
    """
    qubits = circuit.qubits[:]

    if len(qubits) <= 1:
        return qubits

    matrix = build_interaction_matrix(circuit)
    degrees = {q: sum(matrix[q].values()) for q in qubits}

    # Seed: qubit with highest total interaction
    start = max(qubits, key=lambda q: degrees[q])
    chain = [start]
    remaining = set(qubits) - {start}

    while remaining:
        head, tail = chain[0], chain[-1]

        # Best candidate to append to the TAIL
        best_tail = max(remaining, key=lambda r: (matrix[tail].get(r, 0), degrees[r]))
        tail_weight = matrix[tail].get(best_tail, 0)

        # Best candidate to prepend to the HEAD
        best_head = max(remaining, key=lambda r: (matrix[head].get(r, 0), degrees[r]))
        head_weight = matrix[head].get(best_head, 0)

        # Extend in whichever direction has the stronger interaction
        if tail_weight >= head_weight:
            chain.append(best_tail)
            remaining.remove(best_tail)
        else:
            chain.insert(0, best_head)
            remaining.remove(best_head)

    return chain