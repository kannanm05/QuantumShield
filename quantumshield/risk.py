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
    ("RSA-2048",            "asymmetric",      "Shor",             "Quantum-vulnerable", "Plan migration to ML-KEM key establishment"),
    ("ECC (P-256)",         "asymmetric",      "Shor",             "Quantum-vulnerable", "Plan migration; ML-DSA is for signatures"),
    ("Diffie-Hellman",      "key exchange",    "Shor",             "Quantum-vulnerable", "Consider ML-KEM key establishment"),
    ("AES-128",             "symmetric",       "Grover",           "Reduced margin", "Consider AES-256 (about 128-bit effective search strength)"),
    ("AES-256",             "symmetric",       "Grover",           "No immediate change in this model", "Keep under current assumptions"),
    ("SHA-256",             "hash",            "Grover",           "No immediate change in this model", "Review output-size needs for long-term use"),
    ("ML-KEM (FIPS 203)",   "key establishment", "none known",     "Designed to resist known quantum attacks", "Key establishment / encapsulation; deployment still needs review"),
    ("ML-DSA (FIPS 204)",   "digital signature", "none known",     "Designed to resist known quantum attacks", "Digital signatures; it does not establish shared keys"),
    ("BB84 QKD",            "quantum key",     "security under assumptions", "Hardware-dependent protocol", "Requires quantum hardware and authenticated classical communication"),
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


def assess(sector: str, crqc_years: int = 10, shelf_life: int | None = None,
           migration: int | None = None) -> RiskAssessment:
    if not isinstance(crqc_years, int) or isinstance(crqc_years, bool) or crqc_years < 0:
        raise ValueError("crqc_years must be a non-negative integer scenario input")
    if sector not in SECTORS and (shelf_life is None or migration is None):
        raise ValueError("custom sectors require shelf_life and migration inputs")
    default_x, default_y = SECTORS.get(sector, (None, None))
    x = default_x if shelf_life is None else shelf_life
    y = default_y if migration is None else migration
    if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in (x, y)):
        raise ValueError("shelf_life and migration must be non-negative integers")
    return RiskAssessment(sector, x, y, crqc_years)


def assess_all(crqc_years: int = 10) -> list[RiskAssessment]:
    return [assess(s, crqc_years) for s in SECTORS]
