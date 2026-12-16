# Design Thinking Record (Design Thinking for Projects)

The five stages - Empathize, Define, Ideate, Prototype, Test - were applied as follows.

> Topic mapping is based on supplied project materials and transcripts; it is not evidence of live attendance.

> **Honesty note:** no real interviews were conducted. The "users" below are *assumed personas* based on what the
> *Building Quantum Resilience* and *Industry Use Cases* sessions described.

## 1. Empathize
| Assumed user | Situation | Pain point |
|---|---|---|
| Security officer at a bank / hospital | Must protect data that has to stay secret for 10-30 years | "Quantum computing sounds distant and abstract - do I need to act now?" |
| Student / new learner | Hears "Shor", "Grover", "BB84" as separate buzzwords | "I can't see how these pieces fit together." |
| Manager approving a budget | Needs evidence, not hype | "Which of our systems is actually at risk, and by when?" |

Key insight from the sessions: **harvest-now-decrypt-later** attacks make the threat real *today*, even though large quantum computers do not exist yet.

## 2. Define - problem statement
> *How might we show, with working code, how quantum computing **threatens** today's encryption, how quantum
> techniques and post-quantum cryptography can **defend** it, and how urgent migration is for different sectors?*

## 3. Ideate
Ideas considered: (a) BB84 demo only, (b) Shor demo only, (c) quantum game, (d) QRNG app, (e) **one toolkit that tells the
whole story: randomness -> simplified key-exchange demo -> attack -> defence -> risk score**.
Idea (e) was chosen because it uses the most session topics and answers the problem statement end to end.

## 4. Prototype
Six small modules (`qrng`, `bb84`, `shor`, `grover`, `risk`, `secure_channel`) + `run_demo.py` + a Colab notebook.

## 5. Test
* Local checks: 18 tests passed; the ML-KEM integration test was skipped because this machine has an older `cryptography` package and cannot reach PyPI to upgrade it.
* Previously saved demo results: BB84 QBER ~0 % clean / ~24 % with Eve (theory 25 %); Grover 96.3 % (theory 96.1 %); Shor peaks at 0, 4, 8, 12. The notebook has not yet been re-run end-to-end in Colab after the latest changes.
* Next test (future work): let a real student/security officer use it and collect feedback.
