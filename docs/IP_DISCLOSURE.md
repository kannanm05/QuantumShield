# Innovation & IP Note (Patenting Ideas / Owning Your Innovation)

The session described three gates an invention must pass: **novelty**, **inventive step**, and **usefulness / industrial
application**, plus the process *document -> prior-art search -> submit -> evaluation*.

## Documentation (step 1)
Technical description, code and result figures are in this repository (see `README.md`, `results/`).

## Prior-art search (step 2) - what already exists
| Component | Prior art (public knowledge) |
|---|---|
| BB84 key distribution | Bennett & Brassard, 1984 |
| Shor's factoring algorithm | Shor, 1994 |
| Grover's search | Grover, 1996 |
| Mosca's inequality (migration urgency) | Mosca, widely used in post-quantum planning |
| ML-KEM / ML-DSA | NIST FIPS 203 / 204 (2024) |
| Hybrid classical + PQC key derivation | Standard practice recommended in the Resilience session |

## Evaluation (honest conclusion)
* Every individual building block is **already public**, so none of them is novel and this project **does not claim a patentable invention**.
* The integration, code, and documentation were assembled with AI assistance using supplied project materials and session transcripts. This educational repository does not claim a patentable invention. Human contributions and applicable terms should be reviewed before making individual authorship or ownership claims.
* In India, computer programs *per se* are excluded from patent protection (Patents Act, Section 3(k)), so a real filing would need a hardware/technical-effect angle and a professional prior-art search.
* Public disclosure (publishing this repo) would count against novelty for any *future* patent on the same idea - something the session specifically warned about.

## Third-party acknowledgements
Qiskit and Qiskit Aer (IBM, Apache-2.0), `cryptography` (Apache-2.0/BSD), NumPy, Matplotlib, and the 1M1B Quantum Computing Virtual Internship sessions and handbook (Projects 2, 8, 11, 14, 17, 19).
