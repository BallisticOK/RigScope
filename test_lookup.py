import asyncio
import itertools
import json

import httpx
import pytest

import fetch
import lookup
import predictions

SPEC = {
    "cpu": "Intel Core Ultra 5 225F",
    "gpu": "NVIDIA GeForce RTX 5050 8GB",
    "memory": "32GB DDR5-5600",
    "resolution": "1920x1080",
}


def hit(url, title, text):
    return {"url": url, "title": title, "content": text}


REVIEW = hit(
    "https://www.techspot.com/5050",
    "GeForce RTX 5050 review",
    "Cyberpunk 2077 at 1080p High: the RTX 5050 averages 72 fps",
)
FOUND = [
    hit("https://mail.example/", "Sign in", "Manage your email account"),
    hit("https://howmanyfps.com/x", "RTX 5050", "Cyberpunk 2077 RTX 5050 300 fps"),
    hit("https://a.example/fps-calculator/x", "RTX 5050", "Cyberpunk 2077 200 fps"),
    hit("http://plain.example/", "RTX 5050", "Cyberpunk 2077 100 fps"),
    REVIEW,
    REVIEW,
    hit(
        "https://b.example/", "RTX 5050 laptop", "Cyberpunk 2077 RTX 5050 laptop 60 fps"
    ),
]


@pytest.fixture
def web(monkeypatch):
    """A search service and a provider that plays back scripted messages."""
    lookup.cache.clear()
    monkeypatch.setattr(lookup, "turns", itertools.count())
    monkeypatch.setenv("SEARCH_PROVIDER", "searxng")
    monkeypatch.setenv("SEARCH_URL", "http://search:8080")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("LLM_API_KEY", "test")
    state = {"queries": [], "engines": [], "sent": [], "replies": [], "results": FOUND}

    async def get(self, url, **options):
        state["queries"].append(options["params"]["q"])
        state["engines"].append(options["params"].get("engines"))
        return httpx.Response(
            200, request=httpx.Request("GET", url), json={"results": state["results"]}
        )

    async def post(self, url, **options):
        state["sent"].append(json.loads(json.dumps(options["json"])))
        message = state["replies"].pop(0)
        if not isinstance(message, dict):
            message = {"content": message}
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": message}]},
        )

    async def now(*args):
        return None

    monkeypatch.setattr(httpx.AsyncClient, "get", get)
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    monkeypatch.setattr(lookup.asyncio, "sleep", now)
    yield state
    lookup.cache.clear()


def answer(*found):
    found = [{"source": n, "fps": fps} for n, fps in found]
    return json.dumps({"0": {"found": found, "cpu": [120, 160], "gpu": [65, 80]}})


def ask():
    return asyncio.run(
        predictions.predict(SPEC, {"0": "Cyberpunk 2077"}, "High", None)
    )["0"]


def test_estimate_uses_and_cites_web_evidence(web):
    web["replies"] = [answer((1, 72), (2, 60), (99, 72))]
    value = ask()
    evidence = json.loads(web["sent"][0]["messages"][1]["content"])["evidence"]
    # Calculators, repeated and insecure results never reach the model.
    sites = [x["site"] for x in evidence["games"]["0"]]
    assert sites == ["www.techspot.com", "b.example"]
    assert [x["site"] for x in evidence["hardware"]][:2] == sites
    assert (value["low"], value["high"], value["basis"]) == (65, 80, "direct")
    # The laptop chip is a different part, and source 99 does not exist.
    assert [(x["url"], x["fps"]) for x in value["sources"]] == [
        ("https://www.techspot.com/5050", 72)
    ]
    assert "Cyberpunk 2077 RTX 5050 1080p High fps benchmark" in web["queries"]
    # The second request reuses what was already found.
    web["replies"], query = (
        [answer()],
        "Cyberpunk 2077 RTX 5050 1080p High fps benchmark",
    )
    seen = web["queries"].count(query)
    assert ask()["basis"] == "inferred" and web["queries"].count(query) == seen


def test_claims_without_support_are_dropped(web):
    # An invented number is not evidence, even beside a real source.
    web["replies"] = [answer((1, 90))]
    assert (ask()["basis"], ask_again(web, (1, 90))["sources"]) == ("inferred", [])
    web["results"] = FOUND[-1:]
    lookup.cache.clear()
    assert ask_again(web, (1, 60))["basis"] == "similar"


def ask_again(web, *found):
    web["replies"] = [answer(*found)]
    return ask()


def test_model_can_search_and_read(web, monkeypatch):
    def call(name, **arguments):
        function = {"name": name, "arguments": json.dumps(arguments)}
        return {"id": name, "type": "function", "function": function}

    pages = []

    async def page(url):
        pages.append(url)
        return url, "<p>Intro</p><p>RTX 5050 at High: 71 fps</p>", "text/html"

    monkeypatch.setattr(fetch, "page", page)
    calls = [
        call("web_search", query="RTX 5050 Cyberpunk"),
        call("read_page", source=1),
        call("read_page", source=5000),
        call("read_page", source="https://internal.example/"),
        call("shell", command="id"),
    ]
    web["replies"] = [
        {"content": None, "tool_calls": calls},
        {"content": ""},
        "Here is the answer:\n```json\n" + answer((1, 71)) + "\n```",
    ]
    assert ask()["basis"] == "direct"
    results = [m["content"] for m in web["sent"][1]["messages"] if m["role"] == "tool"]
    assert "www.techspot.com" in results[0] and "71 fps" in results[1]
    assert results[2] == "Unknown source" and "could not" in results[3]
    # An empty reply after tools gets a fresh request that still holds the findings.
    last = web["sent"][-1]
    assert "tools" not in last and "71 fps" in last["messages"][-2]["content"]
    # Only addresses that a search returned can be opened, and four calls per turn run.
    assert pages == ["https://www.techspot.com/5050"] and len(results) == 4


def test_search_failure_still_answers(web, monkeypatch):
    async def down(*args, **options):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx.AsyncClient, "get", down)
    web["replies"] = ["thinking...", answer()]
    assert ask()["low"] == 65
    web["replies"] = ["no"] * 5
    with pytest.raises(ValueError, match="JSON"):
        ask()


def test_engines_take_turns(web):
    lookup.turns = iter([0, 1])
    web["results"] = [
        hit(f"https://{i}.example/", "Rust RTX 5050", "Rust RTX 5050 at 90 fps")
        for i in range(5)
    ]
    asyncio.run(lookup.hits("Rust RTX 5050 fps"))
    asyncio.run(lookup.hits("Rust RTX 5050 1080p"))
    web["results"] = web["results"][:1]
    lookup.turns = iter([0])
    asyncio.run(lookup.hits("Rust RTX 5050 1440p"))
    assert web["engines"] == ["yahoo", "google cse", "yahoo", "google cse", "yandex"]


def test_games_without_an_answer_are_asked_again(web):
    web["replies"] = ['{"0": null}', answer((1, 72))]
    assert ask()["basis"] == "direct"
    assert "Cyberpunk 2077" in web["sent"][-1]["messages"][-1]["content"]
    web["replies"] = ['{"0": null}', '{"0": null}']
    assert "low" not in ask()


def test_failed_batch_is_retried_one_game_at_a_time(monkeypatch):
    first = type("Job", (), {"preset": "High", "model": "auto"})
    rows = [type("Row", (), {"title": t}) for t in ("Rust", "Broken", "Doom")]
    asked, saved = [], {}

    async def predict(spec, titles, preset, model):
        asked.append(list(titles.values()))
        if len(titles) > 1:
            raise httpx.ReadTimeout("slow")
        if "Broken" in titles.values():
            raise ValueError("bad answer")
        return {k: {"low": 60} for k in titles}

    monkeypatch.setattr(predictions, "predict", predict)
    monkeypatch.setattr(predictions, "take_batch", lambda: (first, rows, SPEC, {}))
    monkeypatch.setattr(
        predictions, "save_batch", lambda rows, values, prior: saved.update(values)
    )
    assert asyncio.run(predictions.process_batch())
    assert asked == [["Rust", "Broken", "Doom"], ["Rust"], ["Broken"], ["Doom"]]
    assert saved == {"0": {"low": 60}, "1": None, "2": {"low": 60}}


def test_failed_lookup_round_still_gets_an_answer(monkeypatch):
    calls = []

    async def complete(messages, model=None, seconds=45, tools=None):
        calls.append(bool(tools))
        if len(calls) < 3:
            raise httpx.ReadTimeout("slow")
        return {"content": '{"0": null}'}

    monkeypatch.setattr(predictions, "complete", complete)
    talk = [{"role": "user", "content": "x"}]
    assert asyncio.run(predictions.converse(talk, None, object())) == {"0": None}
    assert calls == [True, False, False]
