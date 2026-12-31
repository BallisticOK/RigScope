"""Bounded HTTP client for untrusted URLs. Every hop is resolved, checked and pinned."""

import asyncio
import ipaddress
import socket
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

AGENT = "RigScopeBot/1.0"
TYPES = ("text/html", "application/xhtml+xml", "application/json", "text/plain")
NAT64 = ipaddress.ip_network("64:ff9b::/96")


class Blocked(ValueError):
    """The address or response is not allowed. Retrying will not help."""


def public(address):
    ip = ipaddress.ip_address(address)
    if ip.version == 6:
        embedded = ip.ipv4_mapped or ip.sixtofour or (ip.teredo and ip.teredo[1])
        if ip in NAT64:
            embedded = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
        if embedded and not public(str(embedded)):
            return False
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


async def lookup(host, port):
    loop = asyncio.get_running_loop()
    found = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return list(dict.fromkeys(item[4][0] for item in found))


async def resolve(url):
    """Return the host name and one verified address to connect to."""
    try:
        parts = urlsplit(url)
        port = parts.port or {"http": 80, "https": 443}.get(parts.scheme)
    except ValueError:
        raise Blocked("Invalid address") from None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise Blocked("Use a public HTTP or HTTPS address")
    if parts.username or parts.password or port not in (80, 443):
        raise Blocked("Credentials and custom ports are not allowed")
    try:
        host = parts.hostname.encode("idna").decode()
        addresses = await lookup(host, port)
    except (OSError, UnicodeError):
        raise Blocked("The host could not be resolved") from None
    # One private answer is enough to reject a name that mixes public and private.
    if not addresses or not all(public(a) for a in addresses):
        raise Blocked("That address is not on the public internet")
    return host, addresses[0]


async def hop(client, url, limit):
    host, address = await resolve(url)
    literal = f"[{address}]" if ":" in address else address
    # Connecting to the checked address stops DNS from changing between check and use.
    target = httpx.URL(url).copy_with(host=literal, fragment=None)
    request = client.build_request(
        "GET",
        target,
        headers={
            "Host": host,
            "User-Agent": AGENT,
            "Accept": ", ".join(TYPES),
            "Accept-Encoding": "identity",
            "Accept-Language": "en",
        },
        extensions={"sni_hostname": host},
    )
    response = await client.send(request, stream=True)
    try:
        if response.is_redirect:
            return urljoin(url, response.headers["location"]), None, None
        response.raise_for_status()
        kind = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if kind not in TYPES:
            raise Blocked("Unsupported content type")
        if response.headers.get("content-encoding", "identity") != "identity":
            raise Blocked("Unexpected compressed response")
        body = bytearray()
        async for chunk in response.aiter_raw():
            body += chunk
            if len(body) > limit:
                raise Blocked("The page is too large")
        charset = response.charset_encoding or "utf-8"
        try:
            text = body.decode(charset, "replace")
        except LookupError:
            text = body.decode("utf-8", "replace")
        return None, text, kind
    finally:
        await response.aclose()


async def get(url, limit=3_000_000, seconds=25, check=None):
    async with (
        asyncio.timeout(seconds),
        httpx.AsyncClient(
            timeout=10, follow_redirects=False, trust_env=False
        ) as client,
    ):
        for _ in range(5):
            if check:
                await check(url)
            following, text, kind = await hop(client, url, limit)
            if following is None:
                return url, text, kind
            url = following
    raise Blocked("Too many redirects")


robots = {}


async def allowed(url):
    """Raise when robots.txt disallows the page or cannot be read."""
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    known = robots.get(origin)
    if not known or known[0] < time.time():
        parser = RobotFileParser()
        try:
            _, text, _ = await get(origin + "/robots.txt", limit=500_000, seconds=15)
            parser.parse(text.splitlines())
        except httpx.HTTPStatusError as e:
            if e.response.status_code not in (404, 410):
                raise Blocked("The site refuses automated access") from None
            parser.allow_all = True
            parser.modified()
        if len(robots) > 500:
            robots.clear()
        robots[origin] = known = (time.time() + 86400, parser)
    if not known[1].can_fetch(AGENT, url):
        raise Blocked("The site's robots.txt disallows this page")


async def page(url, **options):
    return await get(url, check=allowed, **options)


BLOCKS = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "tr", "section", "table"}
HIDDEN = {"script", "style", "noscript", "template", "svg", "nav", "footer"}


class Reader(HTMLParser):
    """Collect visible text, table rows, metadata and JSON-LD without running anything."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.data, self.out = {}, [], []
        self.title, self.hidden, self.capture = "", [], None

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "meta":
            name = (a.get("property") or a.get("name") or a.get("itemprop", "")).lower()
            self.meta.setdefault(name, a.get("content", "").strip())
        elif tag == "time" and a.get("datetime"):
            self.meta.setdefault("time", a["datetime"])
        elif tag == "title" and not self.title:
            self.capture = "title"
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.capture = "data"
            self.data.append("")
        if tag in HIDDEN:
            self.hidden.append(tag)
        elif tag in BLOCKS:
            self.out.append("\n")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("title", "script"):
            self.capture = None
        if tag in self.hidden:
            while self.hidden.pop() != tag:
                pass
        elif tag in BLOCKS:
            self.out.append("\n")

    def handle_data(self, value):
        if self.capture == "title":
            self.title += value
        elif self.capture == "data":
            self.data[-1] += value
        elif not self.hidden:
            # Source line breaks inside a sentence are not block breaks.
            self.out.append(" ".join(value.split()) + " " if value.strip() else " ")


def read(html):
    reader = Reader()
    reader.feed(html)
    reader.close()
    lines = (" ".join(line.split()) for line in "".join(reader.out).split("\n"))
    reader.text = "\n".join(line for line in lines if line.strip(" |"))
    return reader
