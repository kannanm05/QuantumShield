"""
Module 1 - Quantum Random Number Generator (QRNG)
=================================================
Session link: "Qiskit 101" (quantum coin toss + quantum six-sided dice),
              "Understanding Qubits" (superposition, measurement).

Idea
----
A qubit in |0> is sent through a Hadamard gate -> (|0> + |1>)/sqrt(2).
Measuring it gives 0 or 1 with 50 % probability each.  We use these random
bits as the *randomness source* for the rest of the project (BB84 choices).

Honest note
-----------
On a simulator the "randomness" is produced by a pseudo-random generator.
On real quantum hardware the same circuit gives physically random bits.
"""
import math

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

_backend = AerSimulator()


def coin_circuit() -> QuantumCircuit:
    """1-qubit circuit: H then measure  ->  fair quantum coin."""
    qc = QuantumCircuit(1, 1)
    qc.h(0)              # superposition: 50 % |0>, 50 % |1>
    qc.measure(0, 0)     # collapse to a classical bit
    return qc


def dice_circuit() -> QuantumCircuit:
    """3-qubit circuit: H on every qubit -> uniform over 0..7."""
    qc = QuantumCircuit(3, 3)
    qc.h([0, 1, 2])
    qc.measure([0, 1, 2], [0, 1, 2])
    return qc


def random_bits(n: int, seed: int | None = None) -> list[int]:
    """Return n random bits, one fresh measurement (shot) per bit."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("n must be a positive integer")
    qc = coin_circuit()
    job = _backend.run(transpile(qc, _backend), shots=n, memory=True,
                       seed_simulator=seed)
    return [int(b) for b in job.result().get_memory()]


def coin_toss_counts(shots: int = 1024, seed: int | None = None) -> dict:
    """Counts for a quantum coin toss (0 = heads, 1 = tails)."""
    if not isinstance(shots, int) or isinstance(shots, bool) or shots < 1:
        raise ValueError("shots must be a positive integer")
    job = _backend.run(transpile(coin_circuit(), _backend), shots=shots,
                       seed_simulator=seed)
    return job.result().get_counts()


def roll_dice(n_rolls: int = 600, seed: int | None = None) -> list[int]:
    """
    Quantum six-sided dice.
    3 qubits give 8 outcomes (0-7).  Outcomes 0 and 7 are rejected
    (rejection sampling) and 1..6 are kept, so each face has probability 1/6.
    """
    if not isinstance(n_rolls, int) or isinstance(n_rolls, bool) or n_rolls < 1:
        raise ValueError("n_rolls must be a positive integer")
    rolls, round_no = [], 0
    while len(rolls) < n_rolls:
        job = _backend.run(transpile(dice_circuit(), _backend),
                           shots=n_rolls * 2, memory=True,
                           seed_simulator=None if seed is None else seed + round_no)
        for m in job.result().get_memory():
            v = int(m, 2)
            if 1 <= v <= 6:
                rolls.append(v)
        round_no += 1
    return rolls[:n_rolls]


def monobit_test(bits: list[int]) -> float:
    """
    NIST-style frequency (monobit) test - a quick sanity check, NOT the
    full NIST suite.  Returns a p-value; p >= 0.01 means this one balance check did not flag a deviation; it does not prove randomness or unpredictability.
    """
    if not bits or any(bit not in (0, 1) for bit in bits):
        raise ValueError("bits must be a non-empty sequence containing only 0 and 1")
    n = len(bits)
    s = sum(2 * b - 1 for b in bits)
    return math.erfc(abs(s) / math.sqrt(n) / math.sqrt(2))
