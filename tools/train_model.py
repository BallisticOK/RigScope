"""Fit the community FPS model from OpenML dataset 42737 (CC BY, Peeters et al.).

    uv run --with numpy tools/train_model.py path/to/dataset.arff

Writes data/community_model.json and data/hardware.json. The dataset's fpsbenchmark
rows are excluded: every game there shares one medium/max ratio, which identifies
calculator output. The remaining rows are player-reported values in 10 FPS bins.
"""

import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

SHA256 = "ceb4f4f295c5e5d0897084642432c42d19f6113ed08a75a5a2d60c43779d404e"
SETTINGS = ["low", "med", "high", "max"]
RESOLUTIONS = ["720", "1080", "1440"]
SHARPNESS = 3.0
CPU_SPECS = ["CpuNumberOfCores", "CpuNumberOfThreads", "CpuTurboClock", "CpuCacheL3"]
CPU_SPECS += ["CpuProcessSize", "CpuTDP"]
GPU_SPECS = ["GpuFP32Performance", "GpuBandwidth", "GpuMemorySize", "GpuPixelRate"]
GPU_SPECS += ["GpuTextureRate", "GpuProcessSize"]


def load(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise SystemExit("Unexpected dataset revision. Review it before training.")
    lines = iter(raw.decode("utf8").splitlines())
    names = []
    for line in lines:
        if line.startswith("@attribute"):
            names.append(re.match(r"@attribute ('[^']+'|\S+)", line)[1].strip("'"))
        if line.startswith("@data"):
            break
    return [
        dict(zip(names, r, strict=True)) for r in csv.reader(lines, quotechar="'") if r
    ]


def number(value):
    return None if value == "?" else float(value)


def design(rows, name, fields):
    """Standardised log specifications per component, missing values at the mean."""
    first = {}
    for r in rows:
        first.setdefault(r[name], r)
    models = sorted(first)
    x = np.array(
        [[number(first[m][f]) or np.nan for f in fields] for m in models], float
    )
    x = np.log(x)
    x = (x - np.nanmean(x, 0)) / np.nanstd(x, 0)
    return models, np.nan_to_num(x)


def softmin(cpu, gpu):
    """Smooth lower envelope of two log ceilings and the CPU's share of the limit."""
    a, b = -SHARPNESS * cpu, -SHARPNESS * gpu
    total = np.logaddexp(a, b)
    return -total / SHARPNESS, np.exp(a - total)


def ordered(a, axis):
    """Average neighbouring violations so heavier settings never raise a ceiling."""
    a = np.moveaxis(a, axis, 0)
    for i in list(range(len(a) - 1)) * 2:
        bad = a[i + 1] > a[i]
        a[i : i + 2] = np.where(bad, (a[i] + a[i + 1]) / 2, a[i : i + 2])


class Model:
    def __init__(self, data, xc, xg, games):
        self.xc, self.xg = xc, xg
        base = np.median(data["y"])
        g, s, r = games, len(SETTINGS), len(RESOLUTIONS)
        self.p = {
            "cpu_base": np.full((g, s), base + 0.4),
            "gpu_base": np.full((g, s, r), base + 0.4),
            "cpu_slope": np.ones(g),
            "gpu_slope": np.ones(g),
            "wc": np.zeros(xc.shape[1]),
            "wg": np.zeros(xg.shape[1]),
            "dc": np.zeros(len(xc)),
            "dg": np.zeros(len(xg)),
        }

    def scores(self):
        p = self.p
        return self.xc @ p["wc"] + p["dc"], self.xg @ p["wg"] + p["dg"]

    def predict(self, d):
        p, (hc, hg) = self.p, self.scores()
        c = p["cpu_base"][d["g"], d["s"]] + p["cpu_slope"][d["g"]] * hc[d["c"]]
        u = p["gpu_base"][d["g"], d["s"], d["r"]] + p["gpu_slope"][d["g"]] * hg[d["u"]]
        return softmin(c, u)

    def fit(self, d, steps=1500, rate=0.02):
        n = len(d["y"])
        # Penalty weights are in units of reports, so rare parts lean on their specs.
        ridge = {"dc": 40.0, "dg": 40.0, "wc": 5.0, "wg": 5.0}
        center = {"cpu_slope": 400.0, "gpu_slope": 400.0}
        m = {k: np.zeros_like(v) for k, v in self.p.items()}
        v2 = {k: np.zeros_like(v) for k, v in self.p.items()}
        for t in range(1, steps + 1):
            p, (hc, hg) = self.p, self.scores()
            pred, share = self.predict(d)
            e = pred - d["y"]
            slope = e / np.sqrt(e * e + 0.05**2)  # smoothed absolute error: median
            gc, gu = slope * share, slope * (1 - share)
            q = {k: np.zeros_like(x) for k, x in p.items()}
            np.add.at(q["cpu_base"], (d["g"], d["s"]), gc)
            np.add.at(q["gpu_base"], (d["g"], d["s"], d["r"]), gu)
            q["cpu_slope"] = np.bincount(d["g"], gc * hc[d["c"]], len(p["cpu_slope"]))
            q["gpu_slope"] = np.bincount(d["g"], gu * hg[d["u"]], len(p["gpu_slope"]))
            q["dc"] = np.bincount(d["c"], gc * p["cpu_slope"][d["g"]], len(hc))
            q["dg"] = np.bincount(d["u"], gu * p["gpu_slope"][d["g"]], len(hg))
            q["wc"], q["wg"] = self.xc.T @ q["dc"], self.xg.T @ q["dg"]
            for k, w in ridge.items():
                q[k] = q[k] + 2 * w * p[k]
            for k, w in center.items():
                q[k] = q[k] + 2 * w * (p[k] - 1)
            step = rate * min(1, 3 * (1 - t / (steps + 1)))
            for k in p:
                grad = q[k] / n
                m[k] = 0.9 * m[k] + 0.1 * grad
                v2[k] = 0.999 * v2[k] + 0.001 * grad**2
                hat = m[k] / (1 - 0.9**t)
                p[k] -= step * hat / (np.sqrt(v2[k] / (1 - 0.999**t)) + 1e-9)
            ordered(p["cpu_base"], 1)
            ordered(p["gpu_base"], 1)
            ordered(p["gpu_base"], 2)
        for _ in range(50):
            ordered(self.p["cpu_base"], 1)
            ordered(self.p["gpu_base"], 1)
            ordered(self.p["gpu_base"], 2)
        return self


def take(d, mask):
    return {k: v[mask] for k, v in d.items()}


def errors(pred, d, games, offsets, floor=5):
    """Compare with the median report of each configuration that has enough reports."""
    groups = defaultdict(list)
    for i, k in enumerate(zip(d["c"], d["u"], d["g"], d["s"], d["r"], strict=True)):
        groups[k].append(i)
    by_game = defaultdict(list)
    for k, idx in groups.items():
        if len(idx) >= floor:
            truth = np.exp(np.median(d["y"][idx]))
            by_game[k[2]].append(abs(np.exp(pred[idx[0]]) - truth) / truth)
    residual = d["y"] - pred
    lo, hi = offsets[d["g"], 0], offsets[d["g"], 1]
    inside = (residual >= lo) & (residual <= hi)
    out = {}
    for i, name in enumerate(games):
        mine = d["g"] == i
        out[name] = {
            "configurations": len(by_game[i]),
            "reports": int(mine.sum()),
            "median_ape": round(100 * float(np.median(by_game[i])), 1)
            if by_game[i]
            else None,
            "coverage": round(100 * float(inside[mine].mean()), 1)
            if mine.any()
            else None,
        }
    every = np.concatenate([v for v in by_game.values() if v])
    return {
        "configurations": len(every),
        "reports": len(pred),
        "median_ape": round(100 * float(np.median(every)), 1),
        "p90_ape": round(100 * float(np.quantile(every, 0.9)), 1),
        "coverage": round(100 * float(inside.mean()), 1),
    }, out


def quantiles(residual, d, games):
    return np.array(
        [np.quantile(residual[d["g"] == g], [0.1, 0.9]) for g in range(games)]
    )


def main():
    rows = load(sys.argv[1])
    cpus, xc = design(rows, "CpuName", CPU_SPECS)
    gpus, xg = design(rows, "GpuName", GPU_SPECS)
    # Zero and above-500 bins are dropped as failed or implausible entries.
    used = [
        r
        for r in rows
        if r["Dataset"] == "userbenchmark" and 10 <= float(r["FPS"]) <= 500
    ]
    games = sorted({r["GameName"] for r in used})
    index = {
        "c": (cpus, "CpuName"),
        "u": (gpus, "GpuName"),
        "g": (games, "GameName"),
        "s": (SETTINGS, "GameSetting"),
        "r": (RESOLUTIONS, "GameResolution"),
    }
    d = {}
    for k, (levels, column) in index.items():
        where = {v: i for i, v in enumerate(levels)}
        d[k] = np.array([where[str(r[column])] for r in used])
    d["y"] = np.log(np.array([float(r["FPS"]) + 5 for r in used]))

    # Split whole CPU and GPU pairs, so no tested combination appears in training.
    rng = np.random.default_rng(42737)
    pair = d["c"] * len(gpus) + d["u"]
    fold = rng.random(len(cpus) * len(gpus))[pair]
    train, calibrate, test = fold < 0.7, (fold >= 0.7) & (fold < 0.85), fold >= 0.85
    model = Model(take(d, train), xc, xg, len(games)).fit(take(d, train))
    part = take(d, calibrate)
    offsets = quantiles(part["y"] - model.predict(part)[0], part, len(games))
    part = take(d, test)
    overall, per_game = errors(model.predict(part)[0], part, games, offsets)

    # Baseline: the training median for the same game, preset and resolution.
    tr = take(d, train)
    cell = defaultdict(list)
    for g, s, r, y in zip(tr["g"], tr["s"], tr["r"], tr["y"], strict=True):
        cell[g, s, r].append(y)
    cell = {k: np.median(v) for k, v in cell.items()}
    guess = np.array(
        [cell[k] for k in zip(part["g"], part["s"], part["r"], strict=True)]
    )
    baseline, _ = errors(guess, part, games, offsets)

    # Whole GPUs held out: the estimate then relies on specifications alone.
    unseen = rng.random(len(gpus))[d["u"]] >= 0.85
    blind = Model(take(d, ~unseen), xc, xg, len(games)).fit(take(d, ~unseen))
    part = take(d, unseen)
    unseen_gpu, _ = errors(blind.predict(part)[0], part, games, offsets)

    final = Model(d, xc, xg, len(games)).fit(d)
    hc, hg = final.scores()
    counts_c, counts_u = (
        np.bincount(d["c"], minlength=len(cpus)),
        np.bincount(d["u"], minlength=len(gpus)),
    )
    cells = np.zeros((len(games), 4, 3), int)
    np.add.at(cells, (d["g"], d["s"], d["r"]), 1)

    def rounded(a):
        return np.round(a, 4).tolist()

    validation = {
        "held_out_pairs": overall,
        "baseline": baseline,
        "held_out_gpus": unseen_gpu,
        "games": per_game,
    }
    report = {
        "revision": 1,
        "source": "https://www.openml.org/d/42737",
        "sha256": SHA256,
        "license": "CC BY (as declared on OpenML)",
        "citation": "Peeters, Melnikov, Huellermeier. Performance Prediction for "
        "Hardware-Software Configurations: A Case Study for Video Games. IDA 2021.",
        "collected": "2020-06",
        "reports": len(used),
        "sharpness": SHARPNESS,
        "settings": SETTINGS,
        "resolutions": RESOLUTIONS,
        "cpu": {
            m: [round(float(hc[i]), 4), int(counts_c[i])]
            for i, m in enumerate(cpus)
            if counts_c[i]
        },
        "gpu": {
            m: [round(float(hg[i]), 4), int(counts_u[i])]
            for i, m in enumerate(gpus)
            if counts_u[i]
        },
        "games": {
            g: {
                "cpu_base": rounded(final.p["cpu_base"][i]),
                "gpu_base": rounded(final.p["gpu_base"][i]),
                "cpu_slope": round(float(final.p["cpu_slope"][i]), 4),
                "gpu_slope": round(float(final.p["gpu_slope"][i]), 4),
                "offsets": rounded(offsets[i]),
                "reports": cells[i].tolist(),
            }
            for i, g in enumerate(games)
        },
        "validation": validation,
    }
    out = Path("data")
    (out / "community_model.json").write_text(
        json.dumps(report, separators=(",", ":")) + "\n", encoding="utf8"
    )

    def specs(name, fields):
        found = {}
        for r in rows:
            if r[name] in found:
                continue
            values = found[r[name]] = {}
            for label, column, scale in fields:
                value = number(r[column])
                if value is not None:
                    value = round(value * scale, 3)
                    values[label] = int(value) if value.is_integer() else value
            if name == "GpuName":
                values["architecture"] = r["GpuArchitecture"]
                if r["GpuMemoryType"] != "?":
                    values["memory_type"] = r["GpuMemoryType"]
        return dict(sorted(found.items()))

    parts = {
        "cpu": specs(
            "CpuName",
            [
                ("cores", "CpuNumberOfCores", 1),
                ("threads", "CpuNumberOfThreads", 1),
                ("base_mhz", "CpuFrequency", 1),
                ("boost_mhz", "CpuTurboClock", 1),
                ("l3_mb", "CpuCacheL3", 1),
                ("tdp_w", "CpuTDP", 1),
                ("process_nm", "CpuProcessSize", 1),
            ],
        ),
        "gpu": specs(
            "GpuName",
            [
                ("vram_mb", "GpuMemorySize", 1),
                ("base_mhz", "GpuBaseClock", 1),
                ("boost_mhz", "GpuBoostClock", 1),
                ("shaders", "GpuNumberOfShadingUnits", 1),
                ("bandwidth_gbs", "GpuBandwidth", 0.001),
                ("bus_bit", "GpuMemoryBus", 1),
                ("process_nm", "GpuProcessSize", 1),
            ],
        ),
    }
    (out / "hardware.json").write_text(
        json.dumps(parts, indent=0, ensure_ascii=False) + "\n", encoding="utf8"
    )
    print(json.dumps(validation, indent=1))


if __name__ == "__main__":
    main()
