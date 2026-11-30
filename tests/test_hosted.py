"""Hosted boundary tests with archived evidence and no local integration services."""

import hashlib
import json
import runpy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from kyron_eval.hosted import create_hosted_app

_root = Path(__file__).resolve().parents[1]
_builder = runpy.run_path(str(_root / "scripts/prepare_vercel.py"))
prepare, assert_safe = _builder["prepare"], _builder["assert_safe"]
verify = runpy.run_path(str(_root / "scripts/verify_hosted_bundle.py"))["verify"]


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    root = tmp_path_factory.mktemp("hosted") / "bundle"
    prepare(root)
    verify(root)
    return root


@pytest.fixture
def client(bundle):
    return TestClient(create_hosted_app(bundle))


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/findings",
        "/calibration",
        "/triage-benchmarks",
        "/voice-demo",
        "/appointments",
        "/architecture",
    ],
)
def test_hosted_pages_render_without_local_services(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert "Protected hosted demo" in response.text
    assert response.headers["cache-control"] == "private, no-store"


def test_archives_labels_and_provenance_are_byte_exact(bundle, client):
    manifest = client.get("/api/hosted/manifest").json()
    assert manifest["archived_runs"] == 87 and manifest["manual_labels"] == 4
    catalog = client.get("/api/runs").json()
    assert len(catalog["runs"]) == 87 and not catalog["artifact_errors"]
    source_root = Path(__file__).resolve().parents[1]
    for entry in manifest["files"]:
        raw = (bundle / "hosted_artifacts" / entry["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
        if entry["transformation"] == "NONE":
            assert raw == (source_root / entry["source"]).read_bytes()
    labels = client.get("/api/runs/run-20261122T192131-6ab4510c25/labels").json()
    assert len(labels) == 4 and all(label["source"] == "human" for label in labels)


def test_hosted_execution_returns_actual_mock_outcomes_without_shared_storage(client):
    before = client.get("/api/runs").json()
    response = client.post(
        "/api/runs", json={"variants": ["A", "B"], "scenario_ids": ["booking-phantom"]}
    )
    assert response.status_code == 201
    run = response.json()
    assert run["configuration"]["hosted_execution"]["storage"] == "RESPONSE_ONLY"
    judgments = {
        r["trace"]["variant"]: {m["name"]: m["status"] for m in r["metrics"]}
        for r in run["results"]
    }
    assert judgments["A"]["false_completion_claim"] == "FAIL"
    assert judgments["B"]["false_completion_claim"] == "PASS"
    assert client.get("/api/runs").json() == before
    assert client.get("/api/runs/" + run["id"]).status_code == 404


@pytest.mark.parametrize(
    "body",
    [{"adapter": "openemr"}, {"adapter": "fhir"}, {"variants": ["LLM"]}, {"variants": ["VOICE"]}],
)
def test_hosted_cannot_execute_external_integrations(client, body):
    assert client.post("/api/runs", json=body).status_code == 403


def test_ehr_probes_and_archive_annotations_are_blocked(client):
    for adapter in ["fhir", "openemr"]:
        assert client.post("/api/ehr/probe?adapter=" + adapter).status_code == 403
    label = client.get("/api/runs/run-20261122T192131-6ab4510c25/labels").json()[0]
    body = {
        key: label[key]
        for key in ["scenario_id", "variant", "label", "rationale", "reviewer", "trace_sha256"]
    }
    assert (
        client.post("/api/runs/run-20261122T192131-6ab4510c25/labels", json=body).status_code == 403
    )


def test_host_and_origin_guards_and_body_limit(bundle, client):
    bad = TestClient(create_hosted_app(bundle), base_url="https://unrelated.example")
    assert bad.get("/health").status_code == 400
    good = TestClient(create_hosted_app(bundle), base_url="https://kyron-eval.vercel.app")
    assert good.get("/health").status_code == 200
    assert (
        client.post(
            "/api/runs", json={}, headers={"origin": "https://attacker.example"}
        ).status_code
        == 403
    )
    assert client.post("/api/runs", content="x" * 65537).status_code == 413


def test_benchmarks_have_scores_and_failures_without_source_context(client):
    catalog = client.get("/api/triage/benchmarks").json()
    run = catalog["runs"][0]
    assert (run["correct"], run["incorrect"], run["unknown"]) == (164, 445, 0)
    cases = client.get("/api/triage/cases").json()
    assert cases["total"] == 609
    assert all(row["context"] == "Source clinical text is not deployed" for row in cases["records"])
    assert client.get("/api/triage/cases?dataset=Sen2Med").json()["records"] == []


def test_secret_shaped_data_is_rejected_and_tampered_bundle_fails(bundle, tmp_path):
    for value in [{"access_token": "example-secret"}, "person@example.com"]:
        with pytest.raises(ValueError):
            assert_safe(value)
    target = tmp_path / "bundle"
    prepare(target)
    path = target / "hosted_artifacts/runs/run-20261122T192100-51f57ddf3e.json"
    path.write_text(json.dumps({"tampered": True}))
    with pytest.raises(AssertionError):
        verify(target)
