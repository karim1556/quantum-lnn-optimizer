def gate_nnc(control, target, order):

    c = order.index(control)
    t = order.index(target)

    return max(0, abs(c - t) - 1)


def circuit_cost(circuit, order):

    cost = 0

    for g in circuit.gates:

        for c in g.controls:

            cost += gate_nnc(c, g.target, order)

    return cost


def mapped_circuit_nnc(mapped_circuit, initial_order):
    """Simulate execution of a mapped circuit (which includes explicit
    swap gates) and compute the total NNC of the non-swap gates.

    Swap gates update the running qubit order so that, by the time each
    original gate is reached, its qubits have been brought adjacent by
    the preceding swaps.  A correctly mapped circuit should return 0.
    """
    current_order = initial_order[:]
    total_nnc = 0

    for g in mapped_circuit.gates:
        if g.name == "swap":
            # apply the swap to the running physical order
            q1 = g.controls[0]
            q2 = g.target
            i = current_order.index(q1)
            j = current_order.index(q2)
            current_order[i], current_order[j] = current_order[j], current_order[i]
        else:
            # measure NNC of the original gate with the current order
            for c in g.controls:
                total_nnc += gate_nnc(c, g.target, current_order)

    return total_nnc