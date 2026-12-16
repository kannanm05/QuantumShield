"""
Module 4 - Grover's search: what it means for symmetric keys
============================================================
Session link: "Quantum Algorithms" (Grover: oracle marks the answer with a
              minus sign, diffuser amplifies it), "Building Quantum Resilience",
              Handbook Project 17.

We search for a hidden n-bit secret key among 2^n candidates.
Classical brute force needs ~N/2 guesses on average; Grover needs ~ (pi/4)*sqrt(N).
That is a QUADRATIC speed-up (not exponential) -> double symmetric key sizes.
"""
import math

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator


def optimal_iterations(n: int) -> int:
    if not isinstance(n, int) or isinstance(n, bool) or n < 2:
        raise ValueError("n must be an integer of at least 2")
    return max(1, math.floor(math.pi / 4 * math.sqrt(2 ** n)))


def grover_circuit(n: int, target: str, iterations: int | None = None) -> QuantumCircuit:
    """Grover circuit that searches for the n-bit string `target` (e.g. '1011')."""
    if not isinstance(target, str) or len(target) != n or not target or set(target) > {"0", "1"}:
        raise ValueError("target must be an n-character binary string")
    k = optimal_iterations(n) if iterations is None else iterations
    qc = QuantumCircuit(n, n)
    qc.h(range(n))                                   # equal superposition of all keys
    for _ in range(k):
        # ---- Oracle: flip the sign (phase) of |target> ----
        for i, bit in enumerate(reversed(target)):   # qubit 0 = right-most character
            if bit == "0":
                qc.x(i)
        qc.h(n - 1)
        qc.mcx(list(range(n - 1)), n - 1)            # multi-controlled Z (via H-MCX-H)
        qc.h(n - 1)
        for i, bit in enumerate(reversed(target)):
            if bit == "0":
                qc.x(i)
        qc.barrier()
        # ---- Diffuser: reflect all amplitudes about their average ----
        qc.h(range(n))
        qc.x(range(n))
        qc.h(n - 1)
        qc.mcx(list(range(n - 1)), n - 1)
        qc.h(n - 1)
        qc.x(range(n))
        qc.h(range(n))
        qc.barrier()
    qc.measure(range(n), range(n))
    return qc


def run_grover(n: int, target: str, iterations: int | None = None,
               shots: int = 2048, seed: int = 5) -> dict:
    backend = AerSimulator()
    qc = transpile(grover_circuit(n, target, iterations), backend, optimization_level=0)
    return backend.run(qc, shots=shots, seed_simulator=seed).result().get_counts()


def theoretical_success(n: int, k: int) -> float:
    """P(success) after k iterations = sin^2((2k+1) * theta), sin(theta) = 1/sqrt(N)."""
    theta = math.asin(1 / math.sqrt(2 ** n))
    return math.sin((2 * k + 1) * theta) ** 2


def key_search_cost(bits: int) -> dict:
    """Average guesses for classical brute force vs Grover iterations (log2 scale)."""
    return dict(bits=bits,
                classical_log2=bits - 1,                       # N/2 = 2^(bits-1)
                grover_log2=bits / 2 + math.log2(math.pi / 4))  # (pi/4) * 2^(bits/2)
