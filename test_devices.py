import sys
import time

import pytest

import db
from test_data import BUILD, account
from test_sharing import switch

sys.path.insert(0, "agent")
import rigscope_agent as agent

RAW = {
    "cpu": [
        {
            "Name": "Intel(R) Core(TM) Ultra 5 225F",
            "NumberOfCores": 10,
            "NumberOfLogicalProcessors": 10,
            "MaxClockSpeed": 3300,
        }
    ],
    "gpu": [
        {"name": "Parsec Virtual Display Adapter", "driver": "0.45", "bytes": None},
        {
            "name": "NVIDIA GeForce RTX 5050",
            "driver": "32.0.16.2147",
            "bytes": 8546942976,
            "active": True,
        },
        {"name": "Intel(R) UHD Graphics 770", "driver": "31.0.1", "bytes": 134217728},
    ],
    "ram": [{"Capacity": 2**34, "SMBIOSMemoryType": 34, "ConfiguredClockSpeed": 5600}]
    * 2,
    "disk": [
        {"name": "WDC", "media": "HDD", "bus": "SATA", "bytes": 1000204886016},
        {"name": "990 PRO", "media": "SSD", "bus": "NVMe", "bytes": 2000398934016},
        {"name": "Stick", "media": "Unspecified", "bus": "USB", "bytes": 3e10},
    ],
    "board": {
        "Manufacturer": "Gigabyte Technology Co., Ltd.",
        "Product": "Z890 UD WIFI6E",
    },
    "bios": {"SMBIOSBIOSVersion": "F17"},
    "os": {"Caption": "Microsoft Windows 11 Pro", "BuildNumber": "26300"},
    "laptop": False,
}


def test_detected_hardware_is_readable():
    found = agent.summarise(RAW, (2560, 1440, 165))
    parts = found.pop("parts")
    assert found == {
        "cpu": "Intel Core Ultra 5 225F",
        "gpu": "NVIDIA GeForce RTX 5050 8GB",
        "memory": "32GB DDR5-5600 · 2×16GB",
        "storage": "2TB NVMe SSD + 1TB HDD",
        "motherboard": "Gigabyte Z890 UD WIFI6E",
        "resolution": "2560x1440",
    }
    assert parts["gpu_driver"] == "621.47" and parts["refresh_hz"] == 165
    assert parts["other_gpus"] == "Intel UHD Graphics 770"
    assert "Stick" not in parts["drives"]
    with pytest.raises(agent.Problem):
        agent.summarise({**RAW, "gpu": RAW["gpu"][:1]})


@pytest.mark.parametrize(
    ("raw", "name"),
    [
        ("Intel(R) Core(TM) i7-6700 CPU @ 3.40GHz", "Intel Core i7-6700"),
        ("13th Gen Intel(R) Core(TM) i5-13600K", "Intel Core i5-13600K"),
        ("AMD Ryzen 7 7800X3D 8-Core Processor           ", "AMD Ryzen 7 7800X3D"),
        ("AMD Ryzen 7 5700U with Radeon Graphics", "AMD Ryzen 7 5700U"),
    ],
)
def test_cpu_names(raw, name):
    assert agent.cpu_name(raw) == name


def test_links_must_be_secure():
    code = "a" * 24
    assert agent.pairing(f" https://rig.example/#pair={code}\n") == (
        "https://rig.example",
        code,
    )
    for bad in (
        f"http://rig.example/#pair={code}",
        f"https://user@rig.example/#pair={code}",
        "https://rig.example/",
        "nonsense",
    ):
        with pytest.raises(agent.Problem):
            agent.pairing(bad)


def test_companion_pairing_and_changes(client):
    hardware = agent.summarise(RAW, (2560, 1440, 165))
    post = account(client, "stranger")
    stranger = dict(client.cookies)
    account(client, "owner")
    owner = dict(client.cookies)

    def versions():
        return client.get("/api/dashboard").json()["versions"]

    def listed():
        return client.get("/api/devices").json()

    def enroll(code):
        client.cookies.clear()
        body = {"code": code, "agent": agent.VERSION, "hardware": hardware}
        reply = post("agent/enroll", body)
        switch(client, owner)
        return reply

    def sync(token, found):
        client.cookies.clear()
        reply = client.post(
            "/api/agent/sync",
            json={"agent": agent.VERSION, "hardware": found},
            headers={"Authorization": "Bearer " + token},
        )
        switch(client, owner)
        return reply

    # A replaced, expired or used code does nothing.
    old = post("devices/pair", {}).json()["code"]
    code = post("devices/pair", {"name": "Main PC"}).json()["code"]
    assert enroll(old).status_code == 403 and not listed()
    with db.engine.begin() as c:
        c.execute(db.devices.update().values(expires=int(time.time()) - 1))
    assert enroll(code).status_code == 403 and not versions()

    code = post("devices/pair", {"name": "Main PC"}).json()["code"]
    reply = enroll(code).json()
    token = reply["token"]
    assert reply["pc"] == "Main PC"
    assert enroll(code).status_code == 403
    (saved,) = versions()
    assert saved["spec"]["gpu"] == hardware["gpu"]
    assert saved["spec"]["parts"]["ram_modules"] == 2
    with db.engine.begin() as c:
        assert token not in str(c.execute(db.devices.select()).all())

    # Driver updates are not upgrades. New parts wait for the owner.
    assert sync("wrong", hardware).status_code == 401
    assert sync("", hardware).status_code == 401
    parts = {**hardware["parts"], "gpu_driver": "700.00"}
    assert sync(token, {**hardware, "parts": parts}).json() == {"changed": []}
    better = {**hardware, "gpu": "NVIDIA GeForce RTX 5070 12GB"}
    assert sync(token, better).json() == {"changed": ["gpu"]}
    assert len(versions()) == 1
    (device,) = listed()
    assert list(device["changes"]) == ["gpu"]

    path = f"devices/{device['id']}/"
    switch(client, stranger)
    assert not listed()
    assert post("devices/pair", {"pc": saved["pc"]}).status_code == 404
    for action in ("upgrade", "remove"):
        assert post(path + action, {}).status_code == 404
    switch(client, owner)
    assert post(path + "upgrade", {}).is_success
    assert [v["spec"]["gpu"] for v in versions()] == [better["gpu"], hardware["gpu"]]
    assert len({v["pc"] for v in versions()}) == 1
    assert post(path + "upgrade", {}).status_code == 409
    assert sync(token, hardware).json() == {"changed": ["gpu"]}
    assert post(path + "replace", {}).is_success
    assert len({v["pc"] for v in versions()}) == 2
    assert post(path + "remove", {}).is_success
    assert sync(token, hardware).status_code == 401 and not listed()


def test_pairing_keeps_typed_details(client):
    post = account(client, "owner")
    typed = {**BUILD, "notes": "quiet fans", "parts": {"psu": "650W", "vram_gb": 6}}
    pc = post("pcs", typed).json()["pc"]
    code = post("devices/pair", {"pc": pc}).json()["code"]
    hardware = agent.summarise(RAW)
    body = {"code": code, "agent": agent.VERSION, "hardware": hardware}
    assert post("agent/enroll", body).json()["pc"] == "Desk"
    new, before = client.get("/api/dashboard").json()["versions"]
    assert new["spec"]["notes"] == "quiet fans"
    assert new["spec"]["parts"]["psu"] == "650W"
    assert new["spec"]["parts"]["vram_gb"] == 8
    assert before["spec"]["gpu"] == BUILD["gpu"]
    assert post("pcs", {**BUILD, "parts": {"cpu_cores": -1}}).status_code == 422
