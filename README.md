# QuantumShield: Quantum Computing Demo

An educational Python project that demonstrates quantum random number generation, BB84 key distribution, toy Shor and Grover algorithms, quantum risk assessment, and a hybrid secure-channel example.

> This is an educational simulation, not production cryptography. The Shor example factors 15 only, QRNG output is simulator-generated, the BB84 flow is simplified, and risk estimates are illustrative assumptions.

## Open and run in Google Colab

1. Open the [QuantumShield demo notebook in Google Colab](https://colab.research.google.com/github/kannanm05/QuantumShield/blob/main/notebooks/QuantumShield_Demo.ipynb).
2. Choose **Runtime → Run all**.
3. The first setup cell clones this public repository and installs the dependencies. Keep the browser tab open while the simulator runs.

No software installation on your computer is needed. Colab needs internet access to download the dependencies and project source.

## Run locally (optional)

```bash
python -m pip install -r requirements.txt jupyter
jupyter notebook notebooks/QuantumShield_Demo.ipynb
# Optional checks: python -m pip install pytest && pytest -q
```

The demo is organized as QRNG → BB84 → Shor → Grover → risk assessment → hybrid secure channel. Explanations and saved notebook visualizations are included in the notebook.

## Project files

- `notebooks/QuantumShield_Demo.ipynb` — walkthrough and runnable demonstration
- `quantumshield/` — reusable project modules
- `run_demo.py` — end-to-end command-line demo that regenerates the figures
- `requirements.txt` — Python packages needed to run the demo
- `results/*.png`, `results/results.json`, `results/run_log.txt` — saved figures and demo results
- `docs/` — design-thinking note, IP note, and presentation outline
- `tests/` — project checks
- `LICENSE` — MIT license

## What this project does NOT implement

- Execution on real quantum hardware. AerSimulator uses software simulation and pseudo-randomness.
- Production-grade BB84: this simplified demo does not implement information reconciliation/error correction, authenticated classical communication, or finite-key security analysis. Its QBER threshold and Toeplitz-hash compression are for teaching and do not certify a secure final key.
- A complete hybrid security protocol. The code demonstrates ML-KEM-768 key encapsulation from the `cryptography` library, HKDF and AES-GCM, but does not authenticate the public key or combine independently certified BB84 and ML-KEM protocols.
- Breaking real-world RSA keys. The Shor demonstration factors N = 15 only.
- Validated industry risk measurements. Sector values are assumptions; the CRQC timeline is a user-selected scenario, not a prediction.

ML-KEM (FIPS 203) establishes/encapsulates shared keys; ML-DSA (FIPS 204) is for digital signatures. Algorithm labels in the risk table describe known quantum threat models and are not guarantees. Do not use this code to protect real communications.

## Risk calculator inputs

The predefined sectors are illustrative. You can also supply your own assumptions: `risk.assess("My sector", crqc_years=15, shelf_life=20, migration=5)`.

## AI assistance and source materials

This project was assembled with AI assistance, including code, explanations, documentation, and the notebook, using project materials and session transcripts supplied for the work. The mapping between modules and session topics reflects those materials; it does not establish personal live attendance. Review and understand the code before presenting or submitting it. The private source transcripts are not included in this repository.


## Fresh Google Colab verification

On 2026-12-16, the notebook was run from top to bottom in a newly allocated Google Colab Python 3 runtime. All 10 code cells completed without errors. This included installing the requirements, running the QRNG, BB84, Shor, Grover and risk demonstrations, and completing ML-KEM-768 encapsulation/decapsulation. Alice's and Bob's shared secrets matched; each independently derived the same HKDF session key; AES-GCM decrypted the demo message; and the attacked BB84 demo channel refused the message as expected. This records one successful run; simulator-generated randomness can change between runs.
