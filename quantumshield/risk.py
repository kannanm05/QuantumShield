"""
Module 5 - Quantum-risk assessment ("Am I safe, and how soon must I migrate?")
==============================================================================
Session link: "Building Quantum Resilience" (harvest-now-decrypt-later,
              Shor vs RSA/ECC, Grover vs symmetric keys, NIST PQC standards,
              hybrid classical + PQC), "Industry Use Cases" (finance, healthcare,
              supply chains ...).

Mosca's inequality
------------------
    X  = years the data must stay secret  (shelf life)
    Y  = years your organisation needs to migrate to quantum-safe crypto
    Z  = years until a cryptographically relevant quantum computer (CRQC) exists

    If  X + Y > Z   ->  data encrypted TODAY can be harvested now and decrypted later.

IMPORTANT: the sector numbers below are ILLUSTRATIVE ASSUMPTIONS for teaching,
not measured data, and Z is a scenario input, not a prediction.
"""
from dataclasses import dataclass

# --- Which algorithms does quantum computing threaten? (from the Resilience session) ---
ALGORITHMS = [
    # name,                 type,              quantum attack,     verdict,        recommendation
    ("RSA-2048",            "asymmetric",      "Shor",             "BROKEN",       "Migrate to ML-KEM / ML-DSA (NIST FIPS 203/204)"),
    ("ECC (P-256)",         "asymmetric",      "Shor",             "BROKEN",       "Migrate to ML-KEM / ML-DSA"),
    ("Diffie-Hellman",      "key exchange",    "Shor",             "BROKEN",       "Use ML-KEM (hybrid with classical)"),
    ("AES-128",             "symmetric",       "Grover",           "WEAKENED",     "Use AES-256 (still ~128-bit effective)"),
    ("AES-256",             "symmetric",       "Grover",           "OK",           "Keep"),
    ("SHA-256",             "hash",            "Grover",           "OK",           "Keep (prefer SHA-384+ for long-term)"),
    ("ML-KEM (FIPS 203)",   "PQC key encaps.", "none known",       "QUANTUM-SAFE", "Adopt, ideally hybrid with classical"),
    ("ML-DSA (FIPS 204)",   "PQC signature",   "none known",       "QUANTUM-SAFE", "Adopt for signatures"),
    ("BB84 QKD",            "quantum key",     "none (physics)",   "QUANTUM-SAFE", "Needs dedicated optical hardware; authenticate the classical channel"),
]

# --- Illustrative sector profiles: (data shelf-life X, migration time Y) in years ---
SECTORS = {
    "Banking & payments":        (10, 7),
    "Healthcare records":        (30, 6),
    "Government & defence":      (25, 8),
    "Supply chain & logistics":  (5, 4),
    "E-commerce & retail":       (3, 3),
}


@dataclass
class RiskAssessment:
    sector: str
    shelf_life: int
    migration: int
    crqc_years: int

    @property
    def exposure_window(self) -> int:
        return self.shelf_life + self.migration

    @property
    def at_risk(self) -> bool:
        return self.exposure_window > self.crqc_years

    @property
    def margin(self) -> int:
        """Positive margin = years of exposure beyond the CRQC date."""
        return self.exposure_window - self.crqc_years

    def verdict(self) -> str:
        if self.at_risk:
            return (f"AT RISK: X+Y = {self.exposure_window} yrs > Z = {self.crqc_years} yrs "
                    f"(exposed by {self.margin} yrs) -> start migration now")
        return (f"OK for now: X+Y = {self.exposure_window} yrs <= Z = {self.crqc_years} yrs "
                f"(buffer {-self.margin} yrs) -> plan migration")


def assess(sector: str, crqc_years: int = 10) -> RiskAssessment:
    x, y = SECTORS[sector]
    return RiskAssessment(sector, x, y, crqc_years)


def assess_all(crqc_years: int = 10) -> list[RiskAssessment]:
    return [assess(s, crqc_years) for s in SECTORS]
