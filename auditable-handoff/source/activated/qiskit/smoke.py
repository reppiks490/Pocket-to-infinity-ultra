import importlib.metadata as md
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
qc = QuantumCircuit(2); qc.h(0); qc.cx(0, 1)
sv = Statevector(qc)
probs = sv.probabilities()
assert abs(probs[0] - 0.5) < 1e-9 and abs(probs[3] - 0.5) < 1e-9, probs
print("PASS qiskit", md.version("qiskit"), "Bell probs", [round(float(p), 4) for p in probs])
print("QUALIFICATION: full offline circuit + statevector simulation; no IBM Quantum network")
