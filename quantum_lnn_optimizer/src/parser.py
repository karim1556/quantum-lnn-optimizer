from src.circuit import Circuit, Gate


def parse_revlib(path):

    qubits = []
    gates = []

    with open(path) as f:

        for line in f:

            line = line.strip()

            if line.startswith(".variables"):
                qubits = line.split()[1:]

            elif line.lower().startswith("t") or line.lower().startswith("v"):

                parts = line.split()

                gate = parts[0]
                args = parts[1:]

                controls = args[:-1]
                target = args[-1] if args else None

                # skip header/comment lines whose qubits aren't in the circuit
                if not target or not all(q in qubits for q in controls + [target]):
                    continue

                gates.append(Gate(gate, controls, target))

    return Circuit(qubits, gates)