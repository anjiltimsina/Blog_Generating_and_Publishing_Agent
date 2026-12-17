"""Bring-your-own AI key: saving, checking, deleting, using it in a run, and token usage."""
from types import SimpleNamespace

import httpx
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from typing_extensions import Annotated, TypedDict
import operator

from app.llm import factory, providers
from app.llm.context import AIConfig, NoAIModel, current_ai, use_ai
from app.llm.providers import AIKeyError, list_models
from app.services import pricing, usage
from app.services.ai_settings import get_ai_config
from app.services.usage import UsageRecorder, _summarize
from tests.test_api import api  # noqa: F401  (the shared API fixture)
from langchain_anthropic import ChatAnthropic

# ---------- the API ----------

def test_no_key_means_no_new_blog(api):
    c = api.client_for(api.make_user(ai=False))
    r = c.post("/runs", data={"topic": "Solar in Nepal"})
    assert r.status_code == 400 and "AI key" in r.json()["detail"]
    assert c.get("/me/ai").json() == {"connected": False}


def test_save_checks_the_key_then_never_returns_it(api, monkeypatch):
    checked = []
    monkeypatch.setattr("app.api.ai.check_model", lambda p, m, k: checked.append((p, m, k)))
    c = api.client_for(api.make_user(ai=False))
    r = c.put("/me/ai", json={"provider": "gemini", "model": "gemini-3.6-flash", "api_key": "AIza-secret-9876"})
    assert r.status_code == 200
    assert checked == [("gemini", "gemini-3.6-flash", "AIza-secret-9876")]
    body = c.get("/me/ai").json()
    assert body["connected"] and body["provider"] == "gemini" and body["key_hint"] == "9876"
    assert "AIza-secret" not in str(body)
    # the AI key is not a publishing account
    assert c.get("/me/integrations").json() == []


def test_change_model_keeps_the_saved_key(api, monkeypatch):
    checked = []
    monkeypatch.setattr("app.api.ai.check_model", lambda p, m, k: checked.append(k))
    uid = api.make_user()  # saved cerebras key csk-test-key-1234
    r = api.client_for(uid).put("/me/ai", json={"provider": "cerebras", "model": "qwen-3.8-27b"})
    assert r.status_code == 200 and checked == ["csk-test-key-1234"]
    # switching provider needs a new key
    r = api.client_for(uid).put("/me/ai", json={"provider": "openai", "model": "gpt-5-mini"})
    assert r.status_code == 422


def test_a_rejected_key_is_not_saved(api, monkeypatch):
    def reject(p, m, k):
        raise AIKeyError("Google Gemini rejected this API key.")

    monkeypatch.setattr("app.api.ai.check_model", reject)
    c = api.client_for(api.make_user(ai=False))
    r = c.put("/me/ai", json={"provider": "gemini", "model": "x", "api_key": "bad"})
    assert r.status_code == 422 and "rejected" in r.json()["detail"]
    assert c.get("/me/ai").json() == {"connected": False}


def test_delete_key_any_time(api):
    uid = api.make_user()
    c = api.client_for(uid)
    assert c.delete("/me/ai").status_code == 204
    assert c.get("/me/ai").json() == {"connected": False}
    assert c.delete("/me/ai").status_code == 404
    with api.Session() as s:
        assert get_ai_config(s, uid) is None


def test_models_endpoint(api, monkeypatch):
    monkeypatch.setattr("app.api.ai.list_models", lambda p, k: ["m-1", "m-2"])
    r = api.client_for(api.make_user()).post("/me/ai/models", json={"provider": "cerebras"})
    assert r.json() == {"models": ["m-1", "m-2"]}


def test_run_shows_its_usage(api):
    uid = api.make_user()
    run_id = api.make_run(uid, "completed")
    from app.db.models import RunEvent

    with api.Session() as s:
        for stage, i, o in [("plan", 1000, 200), ("research", 5000, 800), ("writing", 3000, 2500)]:
            s.add(RunEvent(run_id=run_id, kind="usage", data={
                "stage": stage, "provider": "cerebras", "model": "gpt-oss-120b", "input": i, "output": o}))
        s.commit()
    c = api.client_for(uid)
    detail = c.get(f"/runs/{run_id}").json()["usage"]
    assert detail["total_tokens"] == 12500 and detail["calls"] == 3
    assert [st["stage"] for st in detail["stages"]] == ["plan", "research", "writing"]
    assert detail["cost_usd"] == round((9000 * 0.35 + 3500 * 0.75) / 1e6, 4)
    listed = c.get("/runs").json()[0]["usage"]
    assert listed["total_tokens"] == 12500


def test_old_runs_have_no_usage(api):
    uid = api.make_user()
    run_id = api.make_run(uid, "completed")
    c = api.client_for(uid)
    assert c.get(f"/runs/{run_id}").json()["usage"] is None
    assert c.get("/runs").json()[0]["usage"] is None


# ---------- providers ----------

def _fake_get(payload, status=200):
    def get(url, headers=None, params=None, timeout=None):
        get.seen = (url, headers)
        return httpx.Response(status, json=payload, request=httpx.Request("GET", url))
    return get


def test_list_models_per_provider(monkeypatch):
    get = _fake_get({"models": [
        {"name": "models/gemini-3.6-flash", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/text-embedding-005", "supportedGenerationMethods": ["embedContent"]},
    ]})
    monkeypatch.setattr(providers.httpx, "get", get)
    assert list_models("gemini", "k") == ["gemini-3.6-flash"]
    assert get.seen[1] == {"x-goog-api-key": "k"}  # key in a header, never the URL

    monkeypatch.setattr(providers.httpx, "get", _fake_get({"data": [
        {"id": "gpt-5-mini"}, {"id": "text-embedding-3-small"}, {"id": "whisper-1"}, {"id": "dall-e-3"}]}))
    assert list_models("openai", "k") == ["gpt-5-mini"]

    monkeypatch.setattr(providers.httpx, "get", _fake_get({}, status=401))
    with pytest.raises(AIKeyError, match="rejected"):
        list_models("cerebras", "k")


def test_each_provider_builds_its_model():
    from langchain_cerebras import ChatCerebras
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_openai import ChatOpenAI

    assert isinstance(providers.build_chat_model("cerebras", "gpt-oss-120b", "k", 0.2, "low"), ChatCerebras)
    assert isinstance(providers.build_chat_model("gemini", "gemini-3.6-flash", "k", 0.2, "low"), ChatGoogleGenerativeAI)
    gpt5 = providers.build_chat_model("openai", "gpt-5-mini", "k", 0.2, "low")
    assert isinstance(gpt5, ChatOpenAI) and gpt5.temperature is None  # reasoning models refuse a temperature
    assert providers.build_chat_model("openai", "gpt-4.1", "k", 0.2, "low").temperature == 0.2


def test_check_model_hides_the_key(monkeypatch):
    class Broken:
        def invoke(self, prompt):
            raise RuntimeError("boom for key sk-secret-1")

    monkeypatch.setattr(providers, "build_chat_model", lambda *a, **k: Broken())
    with pytest.raises(AIKeyError) as err:
        providers.check_model("openai", "gpt-5-mini", "sk-secret-1")
    assert "sk-secret-1" not in str(err.value)


# ---------- the run uses its owner's key ----------

def test_no_key_raises_a_clear_error():
    with pytest.raises(NoAIModel, match="Accounts"):
        factory.get_llm(factory.ModelRole.fast)


def test_get_llm_uses_the_current_users_key(monkeypatch):
    built = []
    monkeypatch.setattr(factory, "build_chat_model", lambda *a, **k: built.append(a) or object())
    factory._model.cache_clear()
    with use_ai(AIConfig("gemini", "gemini-3.6-flash", "key-a")):
        factory.get_llm(factory.ModelRole.strong)
    with use_ai(AIConfig("openai", "gpt-5-mini", "key-b")):
        factory.get_llm(factory.ModelRole.strong)
    assert [b[:3] for b in built] == [("gemini", "gemini-3.6-flash", "key-a"), ("openai", "gpt-5-mini", "key-b")]
    factory._model.cache_clear()


def test_key_and_usage_reach_parallel_workers(monkeypatch):
    """The key set by the executor must reach parallel Send workers, and the callback must
    see which node each model call came from."""
    seen_keys, events = [], []
    monkeypatch.setattr(usage, "report", lambda run_id, kind, **d: events.append(d))

    class S(TypedDict):
        topics: list[str]
        done: Annotated[list[str], operator.add]

    def worker(state):
        seen_keys.append(current_ai().api_key)
        FakeListChatModel(responses=["ok"]).invoke("hi")
        return {"done": [state["t"]]}

    g = StateGraph(S)
    g.add_node("research_worker", worker)
    g.add_conditional_edges(START, lambda s: [Send("research_worker", {"t": t}) for t in s["topics"]])
    g.add_edge("research_worker", END)
    graph = g.compile()

    ai = AIConfig("cerebras", "gpt-oss-120b", "user-key")
    with use_ai(ai):
        graph.invoke({"topics": ["a", "b", "c"], "done": []}, {"callbacks": [UsageRecorder("run-1", ai)]})
    assert seen_keys == ["user-key"] * 3
    assert len(events) == 3 and {e["stage"] for e in events} == {"research"}


def test_recorder_reads_tokens(monkeypatch):
    events = []
    monkeypatch.setattr(usage, "report", lambda run_id, kind, **d: events.append((run_id, kind, d)))
    rec = UsageRecorder("run-1", AIConfig("openai", "gpt-5-mini", "k"))
    rec.on_chat_model_start({}, [], run_id="x", metadata={"langgraph_node": "generate_blog"})
    msg = AIMessage(content="hi", usage_metadata={"input_tokens": 120, "output_tokens": 30, "total_tokens": 150})
    rec.on_llm_end(LLMResult(generations=[[ChatGeneration(message=msg)]]), run_id="x")
    assert events == [("run-1", "usage", {"stage": "writing", "provider": "openai", "model": "gpt-5-mini",
                                          "input": 120, "output": 30})]


# ---------- pricing ----------

def test_unknown_price_means_no_cost():
    assert pricing.cost_usd("gemini", "some-new-model", 1000, 1000) is None
    assert pricing.price_of("openai", "gpt-5-mini-2025-08-07") == (0.25, 2.00)
    s = _summarize([
        {"stage": "plan", "provider": "gemini", "model": "mystery", "input": 10, "output": 5},
    ])
    assert s["total_tokens"] == 15 and s["cost_usd"] is None


def test_executor_fails_clearly_without_a_key(api):
    from app.db.models import Run
    from app.services import runs as runs_service

    uid = api.make_user(ai=False)
    run_id = api.make_run(uid, "running")
    runs_service.execute(run_id, {"topic": "x"})
    with api.Session() as s:
        run = s.get(Run, run_id)
        assert run.status == "failed" and "Accounts page" in run.error


def test_executor_uses_the_owners_key_and_records_usage(api, monkeypatch):
    from app.api.runtime import runtime
    from app.services import runs as runs_service

    seen = {}

    class Graph:
        def invoke(self, graph_input, config):
            seen["key"] = current_ai().api_key
            seen["callbacks"] = config["callbacks"]
            return {}

        def get_state(self, config):
            return SimpleNamespace(next=(), tasks=(), values={})

    monkeypatch.setattr(runtime, "graph", Graph())
    uid = api.make_user()
    run_id = api.make_run(uid, "running")
    runs_service.execute(run_id, {"topic": "x"})
    assert seen["key"] == "csk-test-key-1234"
    assert isinstance(seen["callbacks"][0], UsageRecorder)



# ---------- Claude ----------

def test_claude_builds_and_lists_newest_first(monkeypatch):

    claude = providers.build_chat_model("anthropic", "claude-sonnet-5-5", "k", 0.2, "low")
    assert isinstance(claude, ChatAnthropic) and claude.max_tokens == 16000

    get = _fake_get({"data": [{"id": "claude-opus-5-5"}, {"id": "claude-sonnet-5-5"}, {"id": "claude-haiku-5-5"}]})
    monkeypatch.setattr(providers.httpx, "get", get)
    assert list_models("anthropic", "k") == ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]
    assert get.seen[1]["x-api-key"] == "k"
    assert pricing.price_of("anthropic", "claude-sonnet-5-5-20261001") == (2.00, 10.00)


# ---------- the optional image model ----------

def test_image_model_with_its_own_key(api, monkeypatch):
    checked = []
    monkeypatch.setattr("app.api.ai.check_image_model", lambda cfg: checked.append(cfg))
    uid = api.make_user()  # writing key is Cerebras, which can't draw
    c = api.client_for(uid)
    assert c.get("/me/ai/image").json() == {"connected": False}

    # "same key" is refused: the writing key isn't an OpenAI key
    r = c.put("/me/ai/image", json={"provider": "openai", "model": "gpt-image-1.5", "same_key": True})
    assert r.status_code == 422 and "another provider" in r.json()["detail"]

    r = c.put("/me/ai/image", json={"provider": "openai", "model": "gpt-image-1.5", "api_key": "sk-img-5555"})
    assert r.status_code == 200 and checked[0].api_key == "sk-img-5555"
    body = c.get("/me/ai/image").json()
    assert body["connected"] and body["key_hint"] == "5555" and body["problem"] is None
    assert "sk-img" not in str(body)
    assert c.get("/me/integrations").json() == []  # not a publishing account

    with api.Session() as s:
        from app.services.ai_settings import get_image_config
        assert get_image_config(s, uid).api_key == "sk-img-5555"
    assert c.delete("/me/ai/image").status_code == 204
    assert c.get("/me/ai/image").json() == {"connected": False}


def test_image_model_sharing_the_writing_key(api, monkeypatch):
    monkeypatch.setattr("app.api.ai.check_image_model", lambda cfg: None)
    monkeypatch.setattr("app.api.ai.check_model", lambda p, m, k: None)
    uid = api.make_user(ai=False)
    c = api.client_for(uid)
    c.put("/me/ai", json={"provider": "gemini", "model": "gemini-3.6-flash", "api_key": "AIza-writing-1111"})
    r = c.put("/me/ai/image", json={"provider": "gemini", "model": "gemini-nano-banana-2.1", "same_key": True})
    assert r.status_code == 200 and r.json()["same_key"]
    with api.Session() as s:
        from app.services.ai_settings import get_image_config
        assert get_image_config(s, uid).api_key == "AIza-writing-1111"

    # deleting the writing key stops the image model too, and says so
    c.delete("/me/ai")
    body = c.get("/me/ai/image").json()
    assert body["connected"] and body["problem"]
    with api.Session() as s:
        assert get_image_config(s, uid) is None


def test_text_only_blog_gets_no_picture_slots():
    from app.graph.nodes.writing import _image_rule

    with use_ai(AIConfig("anthropic", "m", "k")):
        assert "Do not write any" in _image_rule("medium")
    from app.llm.context import ImageConfig

    with use_ai(AIConfig("anthropic", "m", "k"), ImageConfig("openai", "gpt-image-1.5", "k")):
        assert "[[IMAGE:" in _image_rule("medium")
        assert "Do not write any" in _image_rule("none")


# ---------- stored pictures ----------

def test_pictures_are_public_and_go_with_their_blog(api):
    from app.db.models import RunImage
    from app.services.image_store import save_image

    uid = api.make_user()
    run_id = api.make_run(uid, "completed")
    url = save_image(api.Session, run_id, b"PNGDATA", "image/png")
    name = url.rsplit("/", 1)[1]

    anyone = __import__("fastapi.testclient", fromlist=["TestClient"]).TestClient(api.app)
    r = anyone.get(f"/images/{name}")
    assert r.status_code == 200 and r.content == b"PNGDATA" and r.headers["content-type"] == "image/png"
    assert anyone.get("/images/../../etc.png").status_code == 404
    assert anyone.get("/images/" + "0" * 32 + ".png").status_code == 404

    assert api.client_for(uid).delete(f"/runs/{run_id}").status_code == 204
    with api.Session() as s:
        assert s.query(RunImage).count() == 0
    assert anyone.get(f"/images/{name}").status_code == 404


def test_wordpress_gets_its_own_copy_of_each_picture(api, monkeypatch):
    from app.services.image_store import save_image
    from app.services.integrations import Credentials
    from app.services.publishers import wordpress
    from app.services.publishers.base import Post

    url = save_image(api.Session, None, b"PNGDATA", "image/png")
    monkeypatch.setattr(wordpress, "is_public_http_url", lambda u: True)
    posted = {}

    def post(endpoint, **kw):
        req = httpx.Request("POST", endpoint)
        if endpoint.endswith("/media"):
            posted["media"] = kw["content"]
            return httpx.Response(201, json={"source_url": "https://blog.example/wp-content/uploads/pump.png"}, request=req)
        posted["content"] = kw["json"]["content"]
        return httpx.Response(201, json={"link": "https://blog.example/?p=1"}, request=req)

    monkeypatch.setattr(wordpress.httpx, "post", post)
    creds = Credentials("wordpress", {"url": "https://blog.example", "username": "a"}, "pw")
    html = f'<p><img src="{url}" alt="pump"></p>'
    wordpress.WordPressPublisher().publish(creds, Post("T", "d", "", html), draft=True)
    assert posted["media"] == b"PNGDATA"
    assert "wp-content/uploads/pump.png" in posted["content"] and url not in posted["content"]


# ---------- usage with pictures ----------

def test_usage_counts_pictures_and_their_cost():
    text = {"stage": "writing", "provider": "anthropic", "model": "claude-sonnet-5-5", "input": 1_000_000, "output": 0, "images": 0}
    pic = {"stage": "images", "provider": "openai", "model": "gpt-image-1.5", "input": 0, "output": 0, "images": 1}
    s = _summarize([text, pic, pic])
    assert s["images"] == {"count": 2, "provider": "openai", "model": "gpt-image-1.5", "cost_usd": 0.068}
    assert s["cost_usd"] == round(2.00 + 0.068, 4) and not s["cost_partial"]
    assert s["calls"] == 1 and [st["stage"] for st in s["stages"]] == ["writing"]

    unknown = {**pic, "model": "some-new-painter"}
    s = _summarize([text, unknown])
    assert s["cost_usd"] == 2.00 and s["cost_partial"] and s["images"]["cost_usd"] is None