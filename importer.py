"""Game metadata from store pages. Missing fields stay missing for manual correction."""

import json
import re
from datetime import datetime
from urllib.parse import urlsplit

import fetch

STORES = {
    "store.steampowered.com": "Steam",
    "store.epicgames.com": "Epic Games Store",
    "gog.com": "GOG",
    "ubisoft.com": "Ubisoft",
    "ea.com": "EA App",
    "microsoft.com": "Microsoft Store",
    "xbox.com": "Xbox",
    "playstation.com": "PlayStation",
    "battle.net": "Battle.net",
    "blizzard.com": "Battle.net",
    "itch.io": "itch.io",
}
FIELDS = [
    "title",
    "developer",
    "publisher",
    "released",
    "description",
    "image",
    "genre",
    "platforms",
    "requirements",
]
# The page policy only allows images from these hosts.
IMAGES = (
    "shared.akamai.steamstatic.com",
    "shared.fastly.steamstatic.com",
    "cdn.akamai.steamstatic.com",
)


def platform(url):
    host = (urlsplit(url).hostname or "").lower()
    for domain, name in STORES.items():
        if host == domain or host.endswith("." + domain):
            return name
    return "Website"


def plain(value, size):
    text = fetch.read(str(value or "")).text.replace("\n", " ").strip()
    return text[:size].strip()


def iso(value):
    value = str(value or "").strip()
    for style in ("%d %b, %Y", "%b %d, %Y", "%Y-%m-%d", "%B %d, %Y"):
        try:
            text = value[:10] if style == "%Y-%m-%d" else value
            return datetime.strptime(text, style).date().isoformat()
        except ValueError:
            pass
    return ""


def names(value):
    items = value if isinstance(value, list) else [value]
    found = [i.get("name", "") if isinstance(i, dict) else str(i or "") for i in items]
    return ", ".join(plain(x, 100) for x in found if x)[:200]


async def steam(url):
    app = re.match(r"/(?:agecheck/)?app/(\d+)", urlsplit(url).path)
    if not app:
        return None
    api = f"https://store.steampowered.com/api/appdetails?appids={app[1]}&l=english"
    _, text, _ = await fetch.page(api)
    entry = json.loads(text).get(app[1], {})
    if not entry.get("success"):
        raise fetch.Blocked("Steam has no public details for this app")
    d = entry["data"]
    needs = d.get("pc_requirements") or {}
    return {
        "store_id": "steam:" + app[1],
        "title": plain(d.get("name"), 160),
        "developer": names(d.get("developers", [])),
        "publisher": names(d.get("publishers", [])),
        "released": iso((d.get("release_date") or {}).get("date")),
        "description": plain(d.get("short_description"), 1000),
        "image": str(d.get("header_image", "")),
        "genre": ", ".join(
            plain(g.get("description"), 40) for g in d.get("genres", [])
        )[:200],
        "platforms": ", ".join(
            {"windows": "Windows", "mac": "macOS", "linux": "Linux"}[k]
            for k, v in (d.get("platforms") or {}).items()
            if v and k in ("windows", "mac", "linux")
        ),
        "requirements": {
            k: plain(needs[k], 1500)
            for k in ("minimum", "recommended")
            if isinstance(needs, dict) and needs.get(k)
        },
    }


def structured(blocks):
    """Find a game or product entry in JSON-LD."""
    queue = []
    for block in blocks:
        try:
            queue.append(json.loads(block))
        except ValueError:
            continue
    while queue:
        item = queue.pop(0)
        if isinstance(item, list):
            queue.extend(item)
        elif isinstance(item, dict):
            kinds = item.get("@type", [])
            kinds = kinds if isinstance(kinds, list) else [kinds]
            if {"VideoGame", "Product", "SoftwareApplication"} & set(map(str, kinds)):
                return item
            queue.extend(v for k, v in item.items() if k in ("@graph", "mainEntity"))
    return {}


async def generic(url):
    _, text, _ = await fetch.page(url)
    r = fetch.read(text)
    d = structured(r.data)
    image = d.get("image") or r.meta.get("og:image", "")
    if isinstance(image, list):
        image = image[0] if image else ""
    if isinstance(image, dict):
        image = image.get("url", "")
    return {
        "title": plain(d.get("name") or r.meta.get("og:title") or r.title, 160),
        "developer": names(d.get("author") or d.get("creator") or ""),
        "publisher": names(d.get("publisher") or d.get("brand") or ""),
        "released": iso(d.get("datePublished") or d.get("releaseDate")),
        "description": plain(
            d.get("description")
            or r.meta.get("og:description")
            or r.meta.get("description"),
            1000,
        ),
        "image": str(image),
        "genre": names(d.get("genre") or ""),
        "platforms": names(d.get("operatingSystem") or d.get("gamePlatform") or ""),
        "requirements": {},
    }


ADAPTERS = {"Steam": steam}


async def preview(url):
    store = platform(url)
    found = None
    if adapter := ADAPTERS.get(store):
        found = await adapter(url)
    if found is None:
        found = await generic(url)
    if urlsplit(found["image"]).hostname not in IMAGES:
        found["image"] = ""
    found["store"] = store
    found["url"] = url
    found["missing"] = [k for k in FIELDS if not found.get(k)]
    return found
