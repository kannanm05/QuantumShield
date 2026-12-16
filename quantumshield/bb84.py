"""
Module 2 - BB84 Quantum Key Distribution (QKD) with eavesdropper detection
==========================================================================
Session link: "Building Quantum Resilience" (quantum-safe communication),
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
   Error rate (QBER) ~ 0 %  -> channel is safe.
   QBER too high           -> someone measured the qubits (Eve) -> ABORT.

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

QBER_THRESHOLD = 0.11   # widely used security cut-off for BB84 (~11 %)


@dataclass
class BB84Result:
    n_sent: int
    eve_present: bool
    channel_noise: float
    sifted_len: int
    sample_size: int
    qber: float
    secure: bool
    key_bits: list[int] = field(default_factory=list)   # final key (empty if aborted)

    def summary(self) -> str:
        status = "SECURE - key accepted" if self.secure else "ABORTED - eavesdropper / too much noise"
        return (f"sent={self.n_sent}  sifted={self.sifted_len}  sample={self.sample_size}  "
                f"QBER={self.qber:.1%}  eve={self.eve_present}  noise={self.channel_noise}  -> {status}")


def qubit_circuit(bit: int, alice_basis: int, bob_basis: int,
                  eve_basis: int | None = None) -> QuantumCircuit:
    """
    Circuit for ONE transmitted qubit.
    basis 0 = Z (computational), basis 1 = X (Hadamard).
    If eve_basis is given, Eve performs an intercept-resend attack.
    """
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
    """Run the full BB84 protocol and return a BB84Result."""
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
    k = max(1, int(len(keep) * sample_fraction))
    sample_idx = set(rng.choice(len(keep), size=k, replace=False).tolist())
    errors = sum(a_sift[i] != b_sift[i] for i in sample_idx)
    qber = errors / k
    secure = qber <= threshold

    key = [a_sift[i] for i in range(len(keep)) if i not in sample_idx] if secure else []
    return BB84Result(n, eve, channel_noise, len(keep), k, qber, secure, key)


def detection_probability(sample_size: int) -> float:
    """P(Eve is caught) = 1 - (3/4)^k : each compared bit catches her with prob 1/4."""
    return 1 - 0.75 ** sample_size
