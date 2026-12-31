"""FPS ranges from player reports. See tools/train_model.py for data and validation."""

import json
import math
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).parent / "data"
PRESETS = {"Low": 0, "Medium": 1, "High": 2, "Ultra": 3}
RESOLUTIONS = {"1280x720": 0, "1920x1080": 1, "2560x1440": 2}
# Only the edition that players reported in 2020. Counter-Strike 2, Overwatch 2, GTA V
# Enhanced and ARK: Survival Ascended are different games with different performance.
TITLES = {
    "apex legends": "apexLegends",
    "ark: survival evolved": "arkSurvivalEvolved",
    "battlefield 1": "battlefield1",
    "battlefield 4": "battlefield4",
    "call of duty: black ops 4": "callOfDutyBlackOps4",
    "counter-strike: global offensive": "counterStrikeGlobalOffensive",
    "dota 2": "dota2",
    "fortnite": "fortnite",
    "grand theft auto v (legacy)": "grandTheftAuto5",
    "grand theft auto v legacy": "grandTheftAuto5",
    "gta v legacy": "grandTheftAuto5",
    "league of legends": "leagueOfLegends",
    "minecraft": "minecraft",
    "minecraft: java edition": "minecraft",
    "overwatch": "overwatch",
    "playerunknown's battlegrounds": "playerUnknownsBattlegrounds",
    "pubg: battlegrounds": "playerUnknownsBattlegrounds",
    "rocket league": "rocketLeague",
    "rust": "rust",
    "world of tanks": "worldOfTanks",
}


@lru_cache
def model():
    return json.loads((ROOT / "community_model.json").read_text(encoding="utf8"))


@lru_cache
def hardware():
    return json.loads((ROOT / "hardware.json").read_text(encoding="utf8"))


def clean(text):
    text = re.sub(r"\((?:r|tm)\)|[®™]", " ", text.casefold())
    text = re.sub(r"\b\d+-core\b|@.*", " ", text)
    text = re.sub(r"\b(nvidia|geforce|amd|ati|radeon|intel|core)\b", " ", text)
    text = re.sub(r"\b(cpu|gpu|processor|graphics|desktop|oem|\d+gbps)\b", " ", text)
    text = re.sub(r"\b(rtx|gtx|rx|gt|r[579]|i[3579])[ -]?(?=\d)", r"\1 ", text)
    text = re.sub(r"(?<=\d)\s*(ti|super|xt)\b", r" \1", text)
    return " ".join(text.replace("laptop", "mobile").split())


def split_memory(text):
    found = re.search(r"\b(\d+)\s*(gb|mb)\b", text, re.IGNORECASE)
    if not found:
        return text, None
    size = int(found[1]) * (1000 if found[2].casefold() == "gb" else 1)
    return text[: found.start()] + " " + text[found.end() :], size


@lru_cache
def index(kind):
    out = {}
    for name in hardware()[kind]:
        base = split_memory(name)[0] if kind == "gpu" else name
        out.setdefault(clean(base), []).append(name)
    return out


@lru_cache(maxsize=2048)
def match(kind, text):
    """Resolve typed hardware to one catalogue entry, or None when it is ambiguous."""
    size = None
    if kind == "gpu":
        text, size = split_memory(text)
    names = index(kind).get(clean(text), [])
    if kind == "gpu" and size:
        # Catalogue sizes mix 1000 and 1024 MB per GB.
        names = [
            n
            for n in names
            if abs(hardware()[kind][n].get("vram_mb", 0) - size) <= size * 0.06
        ]
    if len({hardware()[kind][n].get("vram_mb") for n in names}) > 1:
        return None
    if len(names) > 1:
        names = [n for n in names if not re.search(r"\b(OEM|\d+Gbps)\b", n)]
    return names[0] if len(names) == 1 else None


def search(kind, text, most=12):
    """Catalogue entries containing every typed word, shortest names first."""
    wanted = re.findall(r"[a-z0-9]+", text.casefold())
    found = [
        name
        for name in hardware()[kind]
        if all(w in re.sub(r"[^a-z0-9 ]", " ", name.casefold()) for w in wanted)
    ]
    found.sort(key=lambda n: (len(n), n))
    return [{"model": n, "specs": hardware()[kind][n]} for n in found[:most]]


def resolution(text):
    value = text.casefold().replace("×", "x").replace(" ", "")
    short = {"720p": "1280x720", "1080p": "1920x1080", "1440p": "2560x1440"}
    return short.get(value, value)


def tidy(fps):
    """Round to the precision that player reports can support."""
    step = 1 if fps < 20 else 5 if fps < 200 else 10
    return max(1, int(step * round(fps / step)))


def confidence(m, game, reports, cpu_reports, gpu_reports):
    check = m["validation"]["games"][game]
    reasons = [
        f"{reports:,} player reports for this game, preset and resolution",
        f"{cpu_reports:,} reports with this CPU and {gpu_reports:,} with this GPU",
        (
            f"Typical error {check['median_ape']}% across {check['configurations']} "
            "configurations with hardware pairings kept out of training"
        ),
        "Reports date from June 2020. Later patches and drivers are not covered",
        "RAM speed and capacity were not recorded",
    ]
    solid = (
        reports >= 300
        and min(cpu_reports, gpu_reports) >= 200
        and check["configurations"] >= 30
        and check["median_ape"] <= 13
    )
    return ("Moderate" if solid else "Low"), reasons


def estimate(spec, title, preset):
    m = model()
    game = TITLES.get(" ".join(title.casefold().replace("’", "'").split()))
    res = RESOLUTIONS.get(resolution(spec["resolution"]))
    cpu, gpu = match("cpu", spec["cpu"]), match("gpu", spec["gpu"])
    if not game or res is None or cpu not in m["cpu"] or gpu not in m["gpu"]:
        return None
    g, level = m["games"][game], PRESETS[preset]
    reports = g["reports"][level][res]
    if reports < 30:
        return None
    (cpu_score, cpu_reports), (gpu_score, gpu_reports) = m["cpu"][cpu], m["gpu"][gpu]
    if min(cpu_reports, gpu_reports) < 20:
        return None
    a = g["cpu_base"][level] + g["cpu_slope"] * cpu_score
    b = g["gpu_base"][level][res] + g["gpu_slope"] * gpu_score
    k = m["sharpness"]
    ca, cb = math.exp(-k * a), math.exp(-k * b)
    center = -math.log(ca + cb) / k
    share = ca / (ca + cb)
    level_name, reasons = confidence(m, game, reports, cpu_reports, gpu_reports)
    return {
        "typical": tidy(math.exp(center)),
        "low": tidy(math.exp(center + g["offsets"][0])),
        "high": tidy(math.exp(center + g["offsets"][1])),
        "limit": "CPU" if share > 0.65 else "GPU" if share < 0.35 else "Mixed",
        "cpu_ceiling": tidy(math.exp(a)),
        "gpu_ceiling": tidy(math.exp(b)),
        "cpu": cpu,
        "gpu": gpu,
        "confidence": level_name,
        "reasons": reasons,
    }


def estimates(spec, games):
    return [
        {"game": g["id"], "preset": preset, **found}
        for g in games
        for preset in PRESETS
        if (found := estimate(spec, g["title"], preset))
    ]


def method():
    m = model()
    keys = ("source", "license", "citation", "collected", "reports", "validation")
    return {k: m[k] for k in keys}
