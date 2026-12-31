"""Live web evidence for AI estimates, through the operator's own search service.

Search results and pages are untrusted text. The model may ask for more of them, but it
can only open addresses that a search returned, and it never sees account data.
"""

import asyncio
import itertools
import json
import logging
import os
import re
import time
from urllib.parse import urlsplit

import httpx

import fetch

logger = logging.getLogger(__name__)
KEEP = 7 * 86400
# These print a computed number for any combination, so they are not evidence.
CALCULATED = re.compile(
    r"calculator|howmanyfps|pcgamecheck|fps-?checker|bld4me|nkbgaming|evezone|checkfps|theframecoach|chipversus|pc-builds\.|userbenchmark|fpsbench|cpuagent"
    r"|gpucheck|bottleneck|technical\.city|versus\.com|can-?you-?run|game-debate"
    r"|systemrequirementslab|pcgamebenchmark|facebook\.com|tiktok\.com",
    re.IGNORECASE,
)
# Sites that run their own tests, plus recordings of real play.
TESTERS = re.compile(
    r"techspot|tomshardware|techpowerup|gamersnexus|guru3d|computerbase|notebookcheck"
    r"|pcgameshardware|gamegpu|eurogamer|digitalfoundry|hardwaretimes|kitguru|pcgamer"
    r"|igorslab|hwcooling|youtube\.com|reddit\.com",
    re.IGNORECASE,
)
FPS = re.compile(r"\d\s*(?:fps|frames per second)", re.IGNORECASE)
cache = {}
gate = asyncio.Lock()
turns = itertools.count()
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for PC game benchmarks or hardware reviews.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_page",
            "description": "Read the FPS passages of one source by its number.",
            "parameters": {
                "type": "object",
                "properties": {"source": {"type": "integer"}},
                "required": ["source"],
            },
        },
    },
]


def enabled():
    provider = os.getenv("SEARCH_PROVIDER", "")
    return (provider == "searxng" and bool(os.getenv("SEARCH_URL"))) or (
        provider == "brave" and bool(os.getenv("SEARCH_KEY"))
    )


async def request(query, engine=None):
    """Ask the configured service. Its address is trusted configuration."""
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        if os.environ["SEARCH_PROVIDER"] == "brave":
            r = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                params={"q": query, "count": 20},
                headers={"X-Subscription-Token": os.environ["SEARCH_KEY"]},
            )
            r.raise_for_status()
            found = r.json().get("web", {}).get("results", [])
        else:
            r = await client.get(
                os.environ["SEARCH_URL"].rstrip("/") + "/search",
                params={"q": query, "format": "json"}
                | ({"engines": engine} if engine else {}),
            )
            r.raise_for_status()
            found = r.json().get("results", [])
    return [
        {
            "url": x["url"],
            "title": " ".join(str(x.get("title") or "").split())[:160],
            "text": " ".join(
                re.sub(
                    r"<[^>]+>", "", str(x.get("content") or x.get("description") or "")
                ).split()
            )[:400],
        }
        for x in found
        if str(x.get("url", "")).startswith("https://")
    ]


def related(query, hit):
    """Engines sometimes answer servers with unrelated pages. Drop those."""
    terms = {w for w in re.findall(r"\w+", query.casefold()) if len(w) > 2}
    text = set(re.findall(r"\w+", (hit["title"] + " " + hit["text"]).casefold()))
    return len(terms & text) >= min(3, len(terms))


async def hits(query):
    """Related results for a query. Engines take turns so none is hit in bursts."""
    query = " ".join(query.split())[:200]
    known = cache.get(query)
    if known and known[0] > time.time():
        return known[1]
    engines = [None]
    if os.getenv("SEARCH_PROVIDER") == "searxng":
        names = os.getenv("SEARCH_ENGINES", "yahoo,google cse,yandex").split(",")
        names = [n.strip() for n in names if n.strip()]
        turn = next(turns) % max(1, len(names))
        engines = names[turn:] + names[:turn] or [None]
    found, problem = {}, None
    for engine in engines:
        async with gate:
            try:
                batch = await request(query, engine)
            except (httpx.HTTPError, ValueError) as e:
                problem, batch = e, []
            await asyncio.sleep(1)
        for hit in batch:
            if related(query, hit):
                found.setdefault(hit["url"], hit)
        if len(found) >= 4:
            break
    if problem and not found:
        raise problem
    found = list(found.values())
    # An empty answer often means an engine is resting, so do not keep it.
    if found:
        if len(cache) > 3000:
            cache.clear()
        cache[query] = (time.time() + KEEP, found)
    return found


def short(name):
    """A part name the way people search for it."""
    name = re.sub(
        r"\b(?:nvidia|amd|intel|geforce|radeon|\d+\s*gb)\b",
        " ",
        name,
        flags=re.IGNORECASE,
    )
    return " ".join(name.split())


class Notebook:
    """Numbered sources collected for one request."""

    def __init__(self):
        self.sources = []

    def add(self, results, most, rank=None):
        if rank:
            results = sorted(results, key=rank, reverse=True)
        added, seen = [], set()
        for hit in results:
            if CALCULATED.search(hit["url"] + " " + hit["title"]) or not hit["text"]:
                continue
            if hit["url"] in seen:
                continue
            seen.add(hit["url"])
            self.sources.append(dict(hit))
            added.append(
                {
                    "source": len(self.sources),
                    "site": urlsplit(hit["url"]).hostname,
                    "title": hit["title"],
                    "text": hit["text"],
                }
            )
            if len(added) == most:
                break
        return added

    async def search(self, query, most=6, rank=None):
        try:
            found = await hits(query)
        except (httpx.HTTPError, ValueError) as e:
            logger.warning("Search failed: %s", type(e).__name__)
            return []
        return self.add(found, most, rank)

    async def collect(self, spec, titles, preset):
        from evidence import words
        from research import names_part

        cpu, gpu = short(spec["cpu"]), short(spec["gpu"])
        size = spec["resolution"].replace("×", "x")
        size = {"1920x1080": "1080p", "2560x1440": "1440p", "3840x2160": "4K"}.get(
            size, size
        )

        def useful(title):
            """Prefer snippets that give an FPS value for this GPU in this game."""

            def score(hit):
                text = hit["title"] + " " + hit["text"]
                return (
                    2 * bool(FPS.search(hit["text"]))
                    + 2 * names_part("gpu", spec["gpu"], text)
                    + 2 * (words(title) in words(text))
                    + bool(TESTERS.search(hit["url"]))
                )

            return score

        return {
            "hardware": [
                *await self.search(f"{gpu} review {size} average fps benchmarks", 6),
                *await self.search(f"{cpu} gaming benchmark review average fps", 4),
            ],
            "games": {
                key: await self.search(
                    f"{title} {gpu} {size} {preset} fps benchmark", 6, useful(title)
                )
                for key, title in titles.items()
            },
        }

    async def read(self, number):
        try:
            if not 0 < int(number) <= len(self.sources):
                return "Unknown source"
            source = self.sources[int(number) - 1]
            _, html, _ = await fetch.page(source["url"])
            lines = fetch.read(html).text.split("\n")
        except fetch.Blocked as e:
            return str(e)
        except (httpx.HTTPError, TimeoutError, ValueError, TypeError, IndexError):
            return "This page could not be read"
        text = "\n".join(x[:400] for x in lines if FPS.search(x))[:4000]
        if text:
            source["text"] += " " + text
        return text or "No FPS values in the text of this page"

    async def run(self, call):
        try:
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            if name == "web_search":
                return json.dumps(await self.search(str(args["query"])))
            if name == "read_page":
                return await self.read(args["source"])
        except (ValueError, KeyError, TypeError):
            pass
        return "Invalid tool call"
