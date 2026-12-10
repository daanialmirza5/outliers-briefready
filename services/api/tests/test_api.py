from fastapi.testclient import TestClient

from briefready.app import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_analyze_and_recompose_roundtrip():
    r = client.post("/analyze", json={"text": "Need a modern website for my cafe quickly, budget is flexible"})
    assert r.status_code == 200
    body = r.json()
    assert body["counts"]["missing"] > 0 and body["brief"]["markdown"].startswith("# Project brief")
    r2 = client.post("/recompose", json={"request": body["request"], "project_type": body["meta"]["project_type"], "items": body["items"]})
    assert r2.status_code == 200
    assert r2.json()["brief"]["markdown"] == body["brief"]["markdown"]


def test_validation_errors():
    assert client.post("/analyze", json={"text": ""}).status_code == 422
    assert client.post("/analyze", json={"text": "a" * 9000}).status_code == 422


def test_samples_and_graph():
    assert len(client.get("/samples").json()) == 4
    g = client.get("/graph/website").json()
    assert g["source"] == "bundled" and any(d["key"] == "budget" for d in g["decisions"])


def test_reply_endpoint():
    r = client.post("/analyze", json={"text": "Need a website for my bakery quickly"}).json()
    body = {"request": r["request"], "project_type": r["meta"]["project_type"], "items": r["items"],
            "reply": "1. Around 30k", "questions": [{"field": q["field"], "quote": q["quote"], "text": q["text"]["friendly"]} for q in r["questions"]]}
    res = client.post("/reply", json=body)
    assert res.status_code == 200
    data = res.json()
    assert data["replies"] == ["1. Around 30k"] and data["changes"]
