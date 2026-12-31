import pytest

import community

BUILD = {
    "cpu": "Intel Core i7-6700",
    "gpu": "NVIDIA GeForce RTX 2060 6GB",
    "resolution": "1920×1080",
}


@pytest.mark.parametrize(
    ("kind", "text", "expected"),
    [
        ("cpu", "Intel(R) Core(TM) i7-6700 CPU @ 3.40GHz", "Intel Core i7-6700"),
        ("cpu", "i7-6700K", "Intel Core i7-6700K"),
        ("cpu", "AMD Ryzen 5 3600 6-Core Processor", "AMD Ryzen 5 3600"),
        ("cpu", "i7", None),
        ("gpu", "rtx2060", "NVIDIA GeForce RTX 2060"),
        ("gpu", "RTX 2060 12GB", None),
        ("gpu", "RTX 2060 Laptop 6GB", None),
        ("gpu", "Radeon RX 580 8GB", "AMD Radeon RX 580"),
        ("gpu", "GTX 1060", None),
        ("gpu", "GTX 1060 6GB", "NVIDIA GeForce GTX 1060 6 GB 9Gbps"),
        ("gpu", "GTX 1060 3GB", None),
        ("gpu", "RTX 4080 16GB", None),
    ],
)
def test_hardware_matching(kind, text, expected):
    assert community.match(kind, text) == expected


def test_no_estimate_outside_the_evidence():
    title = "Grand Theft Auto V (Legacy)"
    assert community.estimate(BUILD, title, "High")
    for change in (
        {"gpu": "RTX 4080 16GB"},
        {"cpu": "Ryzen 7 9800X3D"},
        {"resolution": "3840x2160"},
    ):
        assert community.estimate({**BUILD, **change}, title, "High") is None
    for other in ("Counter-Strike 2", "Overwatch 2", "Grand Theft Auto V (Enhanced)"):
        assert community.estimate(BUILD, other, "High") is None


def test_estimates_are_ordered():
    for title in community.TITLES:
        rows = [community.estimate(BUILD, title, p) for p in community.PRESETS]
        rows = [r for r in rows if r]
        assert all(r["low"] <= r["typical"] <= r["high"] for r in rows)
        typical = [r["typical"] for r in rows]
        assert typical == sorted(typical, reverse=True)
    better = {**BUILD, "gpu": "RTX 2080 Ti"}
    title = "Apex Legends"
    assert (
        community.estimate(better, title, "Ultra")["typical"]
        >= community.estimate(BUILD, title, "Ultra")["typical"]
    )


def test_published_validation():
    check = community.method()["validation"]
    assert check["held_out_pairs"]["configurations"] > 1000
    assert check["held_out_pairs"]["median_ape"] < 0.7 * check["baseline"]["median_ape"]
    assert 75 <= check["held_out_pairs"]["coverage"] <= 85
    row = community.estimate(
        {**BUILD, "cpu": "i7-7700K", "gpu": "GTX 1080 Ti"}, "Minecraft", "Ultra"
    )
    assert row["confidence"] == "Low"
