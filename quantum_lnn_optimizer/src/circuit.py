class Gate:

    def __init__(self, name, controls, target):
        self.name = name
        self.controls = controls
        self.target = target


class Circuit:

    def __init__(self, qubits, gates):
        self.qubits = qubits
        self.gates = gates