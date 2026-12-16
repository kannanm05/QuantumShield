"""Run with:  pytest -q"""
import pytest
from quantumshield import bb84, grover, qrng, risk, shor, secure_channel as sc


def test_coin_is_roughly_fair():
    c = qrng.coin_toss_counts(2000, seed=1)
    assert 0.45 < c["0"] / 2000 < 0.55


def test_dice_faces_only_1_to_6():
    assert set(qrng.roll_dice(300, seed=2)) <= {1, 2, 3, 4, 5, 6}


def test_bb84_clean_channel_has_no_errors():
    r = bb84.run_bb84(256, seed=1)
    assert r.qber == 0 and r.accepted_for_demo and len(r.key_bits) > 0
    assert len(r.key_bits) <= r.raw_key_len // 2
    assert "not a secure final key" in r.summary()


def test_bb84_detects_eve():
    r = bb84.run_bb84(512, eve=True, seed=1)
    assert r.qber > 0.15 and not r.accepted_for_demo and r.key_bits == []


def test_shor_factors_15():
    counts = shor.run_order_finding(7)
    r, fac = shor.factors_from_counts(counts, 7)
    assert r == 4 and fac == (3, 5)


def test_toy_rsa_is_broken():
    assert shor.toy_rsa_attack()["broken"]


def test_grover_finds_key():
    c = grover.run_grover(4, "1011")
    assert max(c, key=c.get) == "1011" and c["1011"] / 2048 > 0.9


@pytest.mark.parametrize(("n", "target"), [(2, "00"), (3, "101"), (4, "0101")])
def test_grover_varied_targets(n, target):
    counts = grover.run_grover(n, target, seed=13)
    assert counts[target] / sum(counts.values()) > 0.75


def test_mosca_inequality():
    assert risk.RiskAssessment("x", 10, 7, 10).at_risk
    assert not risk.RiskAssessment("x", 3, 3, 10).at_risk


def test_secure_channel_roundtrip_and_eve_block():
    ok = bb84.run_bb84(256, seed=3)
    shared_secret = b"s" * 32
    key = sc.derive_session_key(ok, shared_secret)
    n, ct = sc.encrypt("hello", key)
    assert sc.decrypt(n, ct, key) == "hello"
    with pytest.raises(sc.ChannelCompromised):
        sc.derive_session_key(bb84.run_bb84(512, eve=True, seed=3), shared_secret)


@pytest.mark.skipif(sc.MLKEM768PrivateKey is None, reason="requires cryptography>=48.0.0")
def test_mlkem768_exchange_agrees():
    ciphertext, bob_secret, alice_secret = sc.mlkem768_exchange()
    assert ciphertext and len(bob_secret) == 32 and bob_secret == alice_secret


@pytest.mark.parametrize("kwargs", [
    {"n": 1}, {"sample_fraction": 0}, {"sample_fraction": 1},
    {"channel_noise": -0.1}, {"threshold": 1.1},
])
def test_bb84_rejects_invalid_inputs(kwargs):
    with pytest.raises(ValueError):
        bb84.run_bb84(**kwargs)


def test_input_validation_for_modules():
    with pytest.raises(ValueError): qrng.random_bits(0)
    with pytest.raises(ValueError): qrng.monobit_test([])
    with pytest.raises(ValueError): shor.mod_mult_gate(3, 15)
    with pytest.raises(ValueError): grover.grover_circuit(3, "11")
    with pytest.raises(ValueError): risk.assess("Custom", crqc_years=10)
    custom = risk.assess("Custom", crqc_years=12, shelf_life=8, migration=5)
    assert custom.at_risk
    with pytest.raises(ValueError): sc.derive_session_key(bb84.run_bb84(256, seed=8), b"short")
    with pytest.raises(ValueError): sc.encrypt("hello", b"short")
