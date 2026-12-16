"""
QuantumShield - end-to-end demo
===============================
Runs every module, prints the results, and saves figures + a log to ./results

    python run_demo.py
"""
import collections
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from qiskit.visualization import plot_bloch_multivector

from quantumshield import bb84, grover, qrng, risk, secure_channel as sc, shor

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)
LOG, RESULTS = [], {}


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    LOG.append(line)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight")
    plt.close(fig)
    say(f"   [saved] results/{name}")


# ------------------------------------------------------------------ 1. Qubits
say("\n=== 1. QUBITS, SUPERPOSITION & THE BLOCH SPHERE ===")
qc = QuantumCircuit(4)
qc.x(1)                      # |1>
qc.h(2)                      # |+>
qc.x(3); qc.h(3)             # |->
fig = plot_bloch_multivector(Statevector(qc), title="Single-qubit states:  |0>   |1>   |+>   |->")
save(fig, "fig01_bloch_states.png")

# ------------------------------------------------------------------ 2. QRNG
say("\n=== 2. QUANTUM RANDOM NUMBER GENERATOR (coin + dice) ===")
coin = qrng.coin_toss_counts(1024, seed=1)
rolls = qrng.roll_dice(600, seed=1)
dice = collections.Counter(rolls)
bits = qrng.random_bits(4000, seed=3)
p_val = qrng.monobit_test(bits)
say("coin toss counts :", dict(coin))
say("dice counts      :", dict(sorted(dice.items())))
say(f"monobit balance check on 4000 simulator bits: p = {p_val:.3f}  ({'passes this one check' if p_val >= 0.01 else 'fails this check'})")
RESULTS["qrng"] = dict(coin=dict(coin), dice=dict(sorted(dice.items())), monobit_p=round(p_val, 4))

fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
ax[0].bar(["0 (heads)", "1 (tails)"], [coin.get("0", 0), coin.get("1", 0)], color=["#534AB7", "#1D9E75"])
ax[0].set_title("Quantum coin toss - 1024 shots")
ax[0].set_ylabel("count")
ax[1].bar(range(1, 7), [dice[i] for i in range(1, 7)], color="#534AB7")
ax[1].axhline(100, ls="--", color="gray", lw=1, label="ideal (100 each)")
ax[1].set_title("Quantum 6-sided dice - 600 rolls")
ax[1].set_xlabel("face")
ax[1].legend()
save(fig, "fig02_qrng_coin_dice.png")

# ------------------------------------------------------------------ 3. BB84
say("\n=== 3. BB84 QUANTUM KEY DISTRIBUTION ===")
c1 = bb84.qubit_circuit(1, 1, 0).draw("mpl", fold=-1)
save(c1, "fig03a_bb84_qubit_circuit_no_eve.png")
c2 = bb84.qubit_circuit(1, 1, 0, eve_basis=1).draw("mpl", fold=-1)
save(c2, "fig03b_bb84_qubit_circuit_with_eve.png")

SEEDS = [7, 17, 27, 37, 47]
scenarios = {"No eavesdropper": dict(), "Channel noise p=0.10": dict(channel_noise=0.10),
             "Eve intercept-resend": dict(eve=True)}
means, stds, table = {}, {}, {}
for name, kw in scenarios.items():
    qs = [bb84.run_bb84(1024, seed=s, **kw).qber for s in SEEDS]
    means[name], stds[name] = float(np.mean(qs)), float(np.std(qs))
    table[name] = round(means[name], 4)
    say(f"{name:24s} mean QBER = {means[name]:6.1%}  (+/- {stds[name]:.1%}, {len(SEEDS)} runs)")
RESULTS["bb84_qber"] = table

demo_ok = bb84.run_bb84(512, seed=7)
demo_eve = bb84.run_bb84(512, eve=True, seed=7)
say("example run, clean channel :", demo_ok.summary())
say("example run, Eve present   :", demo_eve.summary())
say(f"P(Eve caught) with a {demo_eve.sample_size}-bit sample = {bb84.detection_probability(demo_eve.sample_size):.10f}")
RESULTS["bb84_runs"] = dict(clean=demo_ok.summary(), eve=demo_eve.summary())

fig, ax = plt.subplots(figsize=(7, 4))
names = list(scenarios)
ax.bar(names, [means[n] * 100 for n in names], yerr=[stds[n] * 100 for n in names],
       color=["#1D9E75", "#EF9F27", "#D85A30"], capsize=5)
ax.axhline(bb84.QBER_THRESHOLD * 100, color="black", ls="--", label="abort threshold (11 %)")
ax.axhline(25, color="gray", ls=":", label="theory with Eve (25 %)")
ax.set_ylabel("QBER (%)")
ax.set_title("BB84: error rate reveals the eavesdropper")
ax.legend()
save(fig, "fig04_bb84_qber_scenarios.png")

say("\nNoise sweep (QBER vs channel noise) ...")
ps = np.round(np.arange(0, 0.55, 0.05), 2)
sweep = [float(np.mean([bb84.run_bb84(1024, channel_noise=float(p), seed=s).qber for s in (7, 17)])) for p in ps]
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(ps, np.array(sweep) * 100, "o-", color="#534AB7", label="simulated")
ax.plot(ps, ps / 2 * 100, "--", color="gray", label="theory: p/2")
ax.axhline(11, color="black", ls="--", lw=1, label="abort threshold (11 %)")
ax.set_xlabel("depolarizing noise p on the channel")
ax.set_ylabel("QBER (%)")
ax.set_title("How much channel noise can BB84 tolerate?")
ax.legend()
save(fig, "fig05_qber_vs_noise.png")
RESULTS["noise_sweep"] = {str(p): round(q, 4) for p, q in zip(ps, sweep)}

# ------------------------------------------------------------------ 4. Shor
say("\n=== 4. SHOR'S ALGORITHM - FACTORING N = 15 AND BREAKING TOY RSA ===")
save(shor.shor_circuit(7).draw("mpl", fold=-1), "fig06_shor_circuit.png")
counts = shor.run_order_finding(7)
r, fac = shor.factors_from_counts(counts, 7)
say("measured phase values y (out of 16):", dict(sorted(counts.items())))
say(f"period r = {r}  ->  factors of 15 = {fac}")
atk = shor.toy_rsa_attack()
say("toy RSA attack:", atk)
RESULTS["shor"] = dict(counts=dict(sorted(counts.items())), period=r, factors=fac, rsa_attack=atk)

fig, ax = plt.subplots(figsize=(7, 3.8))
ys = range(16)
ax.bar(ys, [counts.get(y, 0) for y in ys], color="#534AB7")
ax.set_xticks(list(ys))
ax.set_xlabel("measured value y  (phase = y/16)")
ax.set_ylabel("count (2048 shots)")
ax.set_title("Shor order finding for a=7, N=15: peaks at y = 0, 4, 8, 12  ->  r = 4")
save(fig, "fig07_shor_histogram.png")

# ------------------------------------------------------------------ 5. Grover
say("\n=== 5. GROVER'S ALGORITHM - SEARCHING A 4-BIT KEY ===")
TARGET = "1011"
save(grover.grover_circuit(4, TARGET, iterations=1).draw("mpl", fold=-1), "fig08_grover_circuit_1_iteration.png")
gc = grover.run_grover(4, TARGET)
top = sorted(gc.items(), key=lambda kv: -kv[1])[:3]
say(f"secret key = {TARGET}; iterations = {grover.optimal_iterations(4)}; top results = {top}")
say(f"success probability = {gc[TARGET] / sum(gc.values()):.1%}   (random guess would be {1/16:.1%})")
RESULTS["grover"] = dict(target=TARGET, iterations=grover.optimal_iterations(4),
                         success=round(gc[TARGET] / sum(gc.values()), 4))

fig, ax = plt.subplots(figsize=(8, 3.8))
keys = sorted(gc)
ax.bar(keys, [gc[k] for k in keys], color=["#D85A30" if k == TARGET else "#B4B2A9" for k in keys])
ax.set_title(f"Grover search: secret key {TARGET} found with {gc[TARGET]/2048:.0%} probability")
ax.set_ylabel("count (2048 shots)")
plt.setp(ax.get_xticklabels(), rotation=60)
save(fig, "fig09_grover_histogram.png")

ks = range(0, 7)
measured = []
for k in ks:
    c = grover.run_grover(4, TARGET, iterations=k, seed=20 + k)
    measured.append(c.get(TARGET, 0) / sum(c.values()))
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot(list(ks), measured, "o", color="#D85A30", label="simulated")
ax.plot(list(ks), [grover.theoretical_success(4, k) for k in ks], "-", color="gray", label="theory sin^2((2k+1)θ)")
ax.set_xlabel("Grover iterations k")
ax.set_ylabel("P(find key)")
ax.set_title("More iterations is NOT always better - 3 is optimal for N = 16")
ax.legend()
save(fig, "fig10_grover_success_vs_iterations.png")

fig, ax = plt.subplots(figsize=(7, 4))
bits_axis = np.arange(32, 289, 8)
ax.plot(bits_axis, [grover.key_search_cost(b)["classical_log2"] for b in bits_axis], label="classical brute force", color="#534AB7")
ax.plot(bits_axis, [grover.key_search_cost(b)["grover_log2"] for b in bits_axis], label="Grover", color="#D85A30")
for b in (128, 256):
    ax.axvline(b, ls=":", color="gray")
    ax.text(b + 2, 8, f"AES-{b}", rotation=90, color="gray")
ax.set_xlabel("key length (bits)")
ax.set_ylabel("log2(number of guesses)")
ax.set_title("Grover halves the effective key length -> use AES-256")
ax.legend()
save(fig, "fig11_key_search_scaling.png")
say("AES-128: classical ~2^127 guesses, Grover ~2^64 iterations;  AES-256: Grover ~2^128 -> still safe")

# ------------------------------------------------------------------ 6. Risk
say("\n=== 6. QUANTUM-RISK ASSESSMENT (Mosca's inequality, harvest-now-decrypt-later) ===")
say(f"{'algorithm':20s}{'attack':12s}{'verdict'}")
for name, typ, atk_, verdict, rec in risk.ALGORITHMS:
    say(f"{name:20s}{atk_:12s}{verdict:14s}{rec}")
say("\nSector exposure for scenario Z = 10 years (ILLUSTRATIVE assumptions):")
assessments = risk.assess_all(10)
for a in assessments:
    say(f"  {a.sector:26s} {a.verdict()}")
RESULTS["risk_Z10"] = {a.sector: dict(X=a.shelf_life, Y=a.migration, at_risk=a.at_risk) for a in assessments}

fig, ax = plt.subplots(figsize=(8.5, 3.8))
names_ = [a.sector for a in assessments]
xs = [a.shelf_life for a in assessments]
ys_ = [a.migration for a in assessments]
ax.barh(names_, xs, color="#534AB7", label="X: data shelf-life")
ax.barh(names_, ys_, left=xs, color="#EF9F27", label="Y: migration time")
ax.axvline(10, color="#D85A30", lw=2, label="Z = 10 yrs (scenario: CRQC arrives)")
ax.set_xlabel("years")
ax.set_title("Mosca's inequality: bars that cross the red line are exposed to harvest-now-decrypt-later")
ax.title.set_fontsize(9)
ax.invert_yaxis()
ax.legend(loc="lower right", fontsize=8)
save(fig, "fig12_mosca_sector_risk.png")

# ------------------------------------------------------------------ 7. Secure channel
say("\n=== 7. HYBRID QUANTUM-RESILIENT SECURE CHANNEL ===")
kem_ciphertext, bob_secret, alice_secret = sc.mlkem768_exchange()
assert bob_secret == alice_secret
pqc_secret = bob_secret
msg = "Transfer approved: batch 42 - confidential"
key = sc.derive_session_key(demo_ok, pqc_secret)
nonce, ct = sc.encrypt(msg, key)
say(f"[no Eve]  session key (256-bit) derived from QKD key ({len(demo_ok.key_bits)} bits) + ML-KEM-768 secret; ML-KEM ciphertext length {len(kem_ciphertext)} bytes")
say(f"          ciphertext = {ct.hex()[:48]}...")
say(f"          Bob decrypts -> '{sc.decrypt(nonce, ct, key)}'")
try:
    sc.derive_session_key(demo_eve, pqc_secret)
except sc.ChannelCompromised as e:
    say(f"[Eve on line] channel refused: {e}")
RESULTS["secure_channel"] = dict(message_ok=True, eve_blocked=True)

with open(os.path.join(OUT, "run_log.txt"), "w") as f:
    f.write("\n".join(LOG))
with open(os.path.join(OUT, "results.json"), "w") as f:
    json.dump(RESULTS, f, indent=2, default=str)
say("\nDone. Figures, run_log.txt and results.json are in ./results")
