"""
Module 3 - Shor's algorithm: why RSA is a target
================================================
Session link: "Quantum Algorithms" (Shor), "Building Quantum Resilience"
              (RSA/ECC are broken by a sufficiently capable fault-tolerant quantum
              computer), "Qiskit 101" (Shor implementation).

What we build
-------------
A textbook demonstration that factors N = 15 with quantum order finding
(quantum phase estimation), then uses the factors to break a TOY RSA key.

Honest scope
------------
* N = 15 is tiny; real RSA-2048 needs millions of error-corrected qubits.
* The modular-multiplication gate is built directly from its definition
  (|x> -> |a*x mod 15>) - fine for a demo, not scalable.
"""
from fractions import Fraction
from math import gcd

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate, UnitaryGate
from qiskit_aer import AerSimulator

N = 15
N_COUNT = 4     # counting qubits  -> phase resolution 1/16
N_WORK = 4      # work qubits      -> holds numbers 0..15


def mod_mult_gate(a: int, n: int = N) -> UnitaryGate:
    """Gate U_a with U_a|x> = |a*x mod n>  (x < n);  |x> unchanged for x >= n."""
    if not isinstance(a, int) or isinstance(a, bool) or not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("a and n must be integers")
    if n < 2 or n > 2 ** N_WORK:
        raise ValueError(f"n must be between 2 and {2 ** N_WORK}")
    if not 1 <= a < n:
        raise ValueError("a must satisfy 1 <= a < n")
    if gcd(a, n) != 1:
        raise ValueError("a and n must be coprime for modular multiplication to be a permutation")
    dim = 2 ** N_WORK
    mat = np.zeros((dim, dim))
    for x in range(dim):
        y = (a * x) % n if x < n else x
        mat[y, x] = 1
    return UnitaryGate(mat, label=f"x{a} mod {n}")


def shor_circuit(a: int = 7) -> QuantumCircuit:
    """Quantum phase estimation of U_a.  Counting qubits: 0-3, work qubits: 4-7."""
    assert gcd(a, N) == 1, "a must be coprime with N"
    qc = QuantumCircuit(N_COUNT + N_WORK, N_COUNT)
    qc.h(range(N_COUNT))                 # superposition over all exponents
    qc.x(N_COUNT)                        # work register starts in |1>
    for k in range(N_COUNT):             # controlled-U^(2^k)
        a_k = pow(a, 2 ** k, N)
        qc.append(mod_mult_gate(a_k).control(1), [k] + list(range(N_COUNT, N_COUNT + N_WORK)))
    qc.append(QFTGate(N_COUNT).inverse(), range(N_COUNT))   # interference -> peaks
    qc.measure(range(N_COUNT), range(N_COUNT))
    return qc


def run_order_finding(a: int = 7, shots: int = 2048, seed: int = 11) -> dict:
    """Return measured counts as {integer y: count}."""
    backend = AerSimulator()
    qc = transpile(shor_circuit(a), backend, optimization_level=0)
    raw = backend.run(qc, shots=shots, seed_simulator=seed).result().get_counts()
    return {int(k, 2): v for k, v in raw.items()}


def factors_from_counts(counts: dict, a: int = 7) -> tuple[int, tuple[int, int] | None]:
    """
    Classical post-processing: y/2^4 ~ s/r  ->  continued fractions give r.
    Then gcd(a^(r/2) +- 1, N) gives the factors.
    Returns (r, (p, q)) or (0, None) if no measured peak works.
    """
    for y, _ in sorted(counts.items(), key=lambda kv: -kv[1]):
        if y == 0:
            continue                                  # phase 0 carries no information
        r = Fraction(y, 2 ** N_COUNT).limit_denominator(N).denominator
        for mult in range(1, 4):                      # try r, 2r, 3r ...
            rr = r * mult
            if pow(a, rr, N) == 1 and rr % 2 == 0 and pow(a, rr // 2, N) != N - 1:
                p, q = gcd(pow(a, rr // 2) - 1, N), gcd(pow(a, rr // 2) + 1, N)
                if 1 < p < N and 1 < q < N:
                    return rr, (min(p, q), max(p, q))
    return 0, None


def toy_rsa_attack(message: int = 7, e: int = 3, a: int = 7) -> dict:
    """Break textbook RSA with N = 15 using the Shor demo above."""
    # Public key (N=15, e=3).  Private key is derived from the secret primes 3 and 5.
    p_true, q_true = 3, 5
    d_true = pow(e, -1, (p_true - 1) * (q_true - 1))
    cipher = pow(message, e, N)

    # Eve only knows N, e and the ciphertext.  She factors N with the quantum circuit.
    counts = run_order_finding(a)
    r, fac = factors_from_counts(counts, a)
    assert fac is not None, "Shor demo failed (retry / change seed)"
    p, q = fac
    d = pow(e, -1, (p - 1) * (q - 1))
    recovered = pow(cipher, d, N)
    return dict(N=N, e=e, ciphertext=cipher, period_r=r, factors=fac,
                private_key_d=d, recovered=recovered, original=message,
                broken=(recovered == message and d == d_true))
