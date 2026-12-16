# QuantumShield: Quantum Computing Demo

An educational Python project that demonstrates quantum random number generation, BB84 key distribution, toy Shor and Grover algorithms, quantum risk assessment, and a hybrid secure-channel example.

> This is a simulator-based learning project, not production cryptography. The Shor example factors 15 only, the quantum random numbers are simulator-generated, and the post-quantum shared secret is a placeholder. Risk estimates are illustrative assumptions.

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

## Scope and limitations

All algorithms run in simulation. The RSA example uses N = 15 and does not demonstrate breaking real-world keys. The BB84 implementation is a simplified educational model. The hybrid channel uses random bytes as a stand-in for an ML-KEM shared secret; it does not implement ML-KEM. Do not use this code to protect real communications.

## AI assistance and source materials

This project was assembled with AI assistance, including code, explanations, documentation, and the notebook, using project materials and session transcripts supplied for the work. The mapping between modules and session topics reflects those materials; it does not establish personal live attendance. Review and understand the code before presenting or submitting it. The private source transcripts are not included in this repository.
