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
    assert r.qber == 0 and r.secure and len(r.key_bits) > 0


def test_bb84_detects_eve():
    r = bb84.run_bb84(512, eve=True, seed=1)
    assert r.qber > 0.15 and not r.secure and r.key_bits == []


def test_shor_factors_15():
    counts = shor.run_order_finding(7)
    r, fac = shor.factors_from_counts(counts, 7)
    assert r == 4 and fac == (3, 5)


def test_toy_rsa_is_broken():
    assert shor.toy_rsa_attack()["broken"]


def test_grover_finds_key():
    c = grover.run_grover(4, "1011")
    assert max(c, key=c.get) == "1011" and c["1011"] / 2048 > 0.9


def test_mosca_inequality():
    assert risk.RiskAssessment("x", 10, 7, 10).at_risk
    assert not risk.RiskAssessment("x", 3, 3, 10).at_risk


def test_secure_channel_roundtrip_and_eve_block():
    ok = bb84.run_bb84(256, seed=3)
    key = sc.derive_session_key(ok, b"s" * 32)
    n, ct = sc.encrypt("hello", key)
    assert sc.decrypt(n, ct, key) == "hello"
    with pytest.raises(sc.ChannelCompromised):
        sc.derive_session_key(bb84.run_bb84(512, eve=True, seed=3), b"s" * 32)
