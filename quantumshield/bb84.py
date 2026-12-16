"""
Module 2 - BB84 Quantum Key Distribution (QKD) with eavesdropper detection
==========================================================================
Session link: "Building Quantum Resilience" (quantum-resilient communication),
              "Understanding Qubits" (bases, measurement, collapse),
              Handbook Projects 8 and 14 (BB84).

Protocol (plain English)
------------------------
1. Alice picks random bits and a random basis (Z or X) for each bit and sends
   one qubit per bit.
2. Bob measures each qubit in his own random basis.
3. They publicly compare BASES (never bits).  Where the bases match, the bits
   agree  ->  "sifted key".
4. They sacrifice a random sample of the sifted key and compare it publicly.
   Low observed QBER is a session acceptance condition; by itself it does
   NOT establish that a final key is secure.
5. This teaching simulation applies a toy Toeplitz-hash compression to the
   remaining bits to illustrate privacy amplification.

Why Eve is caught: an intercept-resend attacker guesses the wrong basis half
of the time, and each wrong guess gives Bob a wrong bit half of the time.
Expected QBER with Eve = 1/2 * 1/2 = 25 %.
"""
from dataclasses import dataclass, field

import numpy as np
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error

from .qrng import random_bits

QBER_THRESHOLD = 0.11   # illustrative demo threshold, not a universal safe limit


@dataclass
class BB84Result:
    n_sent: int
    eve_present: bool
    channel_noise: float
    sifted_len: int
    sample_size: int
    qber: float
    accepted_for_demo: bool
    key_bits: list[int] = field(default_factory=list)   # toy compressed key; not a certified secure key
    raw_key_len: int = 0

    def summary(self) -> str:
        status = "DEMO ACCEPTED (not a secure final key)" if self.accepted_for_demo else "ABORTED - QBER above demo threshold"
        return (f"sent={self.n_sent}  sifted={self.sifted_len}  sample={self.sample_size}  "
                f"QBER={self.qber:.1%}  eve={self.eve_present}  noise={self.channel_noise}  -> {status}")


def qubit_circuit(bit: int, alice_basis: int, bob_basis: int,
                  eve_basis: int | None = None) -> QuantumCircuit:
    """
    Circuit for ONE transmitted qubit.
    basis 0 = Z (computational), basis 1 = X (Hadamard).
    If eve_basis is given, Eve performs an intercept-resend attack.
    """
    values = (bit, alice_basis, bob_basis) if eve_basis is None else (bit, alice_basis, bob_basis, eve_basis)
    if any(value not in (0, 1) for value in values):
        raise ValueError("bits and bases must be 0 or 1")
    q = QuantumRegister(1, "q")
    eve_c = ClassicalRegister(1, "eve")
    bob_c = ClassicalRegister(1, "bob")
    qc = QuantumCircuit(q, eve_c, bob_c) if eve_basis is not None else QuantumCircuit(q, bob_c)

    # --- Alice encodes ---
    if bit:
        qc.x(0)                       # bit 1 -> |1>
    if alice_basis:
        qc.h(0)                       # X basis: |+> or |->
    qc.barrier()
    qc.id(0)                          # the quantum channel (noise is attached to this gate)

    # --- Eve (optional): measure, then re-send what she saw ---
    if eve_basis is not None:
        if eve_basis:
            qc.h(0)
        qc.measure(0, eve_c[0])
        qc.reset(0)
        with qc.if_test((eve_c, 1)):
            qc.x(0)                   # re-prepare the bit Eve measured
        if eve_basis:
            qc.h(0)
        qc.barrier()

    # --- Bob measures ---
    if bob_basis:
        qc.h(0)
    qc.measure(0, bob_c[0])
    return qc


def _make_backend(channel_noise: float) -> AerSimulator:
    """Depolarizing noise on the channel ('id' gate). Bit-flip prob ~ p/2."""
    if channel_noise <= 0:
        return AerSimulator()
    nm = NoiseModel()
    nm.add_all_qubit_quantum_error(depolarizing_error(channel_noise, 1), ["id"])
    return AerSimulator(noise_model=nm)


def run_bb84(n: int = 512, eve: bool = False, channel_noise: float = 0.0,
             sample_fraction: float = 0.5, seed: int = 7,
             threshold: float = QBER_THRESHOLD) -> BB84Result:
    """Run simplified BB84 and toy privacy amplification for classroom use."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 2:
        raise ValueError("n must be an integer of at least 2")
    if not 0 < sample_fraction < 1:
        raise ValueError("sample_fraction must be greater than 0 and less than 1")
    if not 0.0 <= channel_noise <= 1.0:
        raise ValueError("channel_noise must be between 0 and 1")
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0 and 1")
    # All random choices come from our quantum random number generator (Module 1)
    alice_bits = random_bits(n, seed=seed)
    alice_bases = random_bits(n, seed=seed + 1)
    bob_bases = random_bits(n, seed=seed + 2)
    eve_bases = random_bits(n, seed=seed + 3) if eve else [None] * n

    backend = _make_backend(channel_noise)
    circuits = [qubit_circuit(alice_bits[i], alice_bases[i], bob_bases[i], eve_bases[i])
                for i in range(n)]
    tcirc = transpile(circuits, backend, optimization_level=0)
    mem = backend.run(tcirc, shots=1, memory=True, seed_simulator=seed).result()
    # 'bob' register was added last, so it is the left-most token in each result string
    bob_bits = [int(mem.get_memory(i)[0].split()[0]) for i in range(n)]

    # --- Sifting: keep positions where Alice's and Bob's bases agree ---
    keep = [i for i in range(n) if alice_bases[i] == bob_bases[i]]
    a_sift = [alice_bits[i] for i in keep]
    b_sift = [bob_bits[i] for i in keep]

    # --- Error estimation: publicly compare a random sample ---
    rng = np.random.default_rng(seed)
    if len(keep) < 2:
        raise ValueError("too few sifted bits for both a sample and a remaining key")
    k = min(len(keep) - 1, max(1, int(len(keep) * sample_fraction)))
    sample_idx = set(rng.choice(len(keep), size=k, replace=False).tolist())
    errors = sum(a_sift[i] != b_sift[i] for i in sample_idx)
    qber = errors / k
    accepted = qber <= threshold
    raw_key = [a_sift[i] for i in range(len(keep)) if i not in sample_idx] if accepted else []
    if accepted and len(raw_key) < 2:
        accepted = False
        raw_key = []
    key = _toy_privacy_amplification(raw_key, seed) if raw_key else []
    return BB84Result(n, eve, channel_noise, len(keep), k, qber, accepted, key, len(raw_key))


def _toy_privacy_amplification(raw_bits: list[int], seed: int) -> list[int]:
    """Compress with a random Toeplitz hash (teaching illustration only)."""
    output_len = min(256, len(raw_bits) // 2)
    if output_len == 0:
        return []
    if any(bit not in (0, 1) for bit in raw_bits):
        raise ValueError("raw_bits must contain only 0 and 1")
    rng = np.random.default_rng(seed + 5)
    toeplitz_seed = rng.integers(0, 2, size=len(raw_bits) + output_len - 1, dtype=np.uint8)
    matrix = np.empty((output_len, len(raw_bits)), dtype=np.uint8)
    for row in range(output_len):
        for col in range(len(raw_bits)):
            matrix[row, col] = toeplitz_seed[col - row + output_len - 1]
    return (matrix @ np.asarray(raw_bits, dtype=np.uint8) % 2).astype(int).tolist()


def detection_probability(sample_size: int) -> float:
    """P(Eve is caught) = 1 - (3/4)^k : each compared bit catches her with prob 1/4."""
    if not isinstance(sample_size, int) or isinstance(sample_size, bool) or sample_size < 0:
        raise ValueError("sample_size must be a non-negative integer")
    return 1 - 0.75 ** sample_size
