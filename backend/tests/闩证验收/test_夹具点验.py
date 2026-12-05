"""夹具点验：torque_latch_ok 绿、torque_latch_torn 撕票红。"""
from app.modules import torque_latch_gate


def test_夹具_torque_latch_ok(torque_latch_ok):
    c = torque_latch_ok["c"]
    绿 = torque_latch_gate.点动(c, torque_latch_ok["臂号"], torque_latch_ok["证号"])
    assert 绿["ok"] and 绿["态"] == "绿"


def test_夹具_torque_latch_torn(torque_latch_torn):
    c = torque_latch_torn["c"]
    红 = torque_latch_gate.点动(c, torque_latch_torn["臂号"], torque_latch_torn["撕证号"])
    assert 红["ok"] is False and 红["错码"] == "闩证已撕"
