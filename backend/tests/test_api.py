from __future__ import annotations

from pathlib import Path

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "sample_lab_report.txt"


def test_health_reports_reference_version(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["n_analytes"] > 0
    assert body["reference_ranges_version"]


def test_root_carries_disclaimer(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "DIAGNOSIS" in r.json()["disclaimer"].upper()


def test_login_returns_token(client):
    from app.config import get_settings

    s = get_settings()
    r = client.post("/auth/token", json={"email": s.demo_user, "password": s.demo_password})
    assert r.status_code == 200
    assert r.json()["access_token"]
    assert r.json()["role"] == s.demo_role


def test_login_rejects_bad_credentials(client):
    r = client.post("/auth/token", json={"email": "nobody@example.com", "password": "x"})
    assert r.status_code == 401


def test_upload_requires_auth(client):
    with open(SAMPLE, "rb") as f:
        r = client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    assert r.status_code in (401, 403)


def test_upload_and_get_results(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post(
            "/reports/upload",
            files={"file": ("sample_lab_report.txt", f, "text/plain")},
        )
    assert up.status_code == 201, up.text
    body = up.json()
    assert body["status"] == "completed"
    assert "DIAGNOSIS" in body["disclaimer"].upper()
    report_id = body["report_id"]

    res = auth_client.get(f"/reports/{report_id}")
    assert res.status_code == 200
    result = res.json()
    assert result["status"] == "completed"
    assert result["patient"]["age"] == 54
    assert result["patient"]["sex"] == "male"
    assert len(result["results"]) >= 14
    assert result["n_critical"] == 1  # potassium
    assert result["n_abnormal"] >= 13
    assert "disclaimer" in result

    potassium = next(r for r in result["results"] if r["analyte"] == "potassium")
    assert potassium["flag"] == "critical_high"
    assert potassium["reference_range"]["source"]


def test_upload_with_explicit_patient_context(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post(
            "/reports/upload",
            files={"file": ("sample.txt", f, "text/plain")},
            data={"age": "30", "sex": "female"},
        )
    assert up.status_code == 201
    report_id = up.json()["report_id"]
    res = auth_client.get(f"/reports/{report_id}").json()
    assert res["patient"]["age"] == 30
    assert res["patient"]["sex"] == "female"
    assert res["patient"]["source"] == "user"


def test_get_missing_report_404(auth_client):
    r = auth_client.get("/reports/does-not-exist")
    assert r.status_code == 404


def test_reasoning_endpoint(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post(
            "/reports/upload",
            files={"file": ("sample_lab_report.txt", f, "text/plain")},
        )
    report_id = up.json()["report_id"]

    r = auth_client.get(f"/reports/{report_id}/reasoning")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["abstained"] is False
    assert len(body["differentials"]) >= 5
    assert any("potassium" in f.lower() for f in body["urgent_flags"])
    assert "NON-DIAGNOSTIC" in body["disclaimer"].upper()
    # Every differential is grounded and bounded.
    for d in body["differentials"]:
        assert 0.0 <= d["confidence"] <= 1.0
        assert d["evidence"]

    # Second call is served from cache (same generated_at).
    r2 = auth_client.get(f"/reports/{report_id}/reasoning")
    assert r2.json()["generated_at"] == body["generated_at"]


def test_reasoning_missing_report_404(auth_client):
    r = auth_client.get("/reports/nope/reasoning")
    assert r.status_code == 404


def test_rag_status(auth_client):
    r = auth_client.get("/rag/status")
    assert r.status_code == 200
    body = r.json()
    assert body["n_chunks"] > 0
    assert body["corpus_version"]


def test_rag_query_grounded_and_cited(auth_client):
    r = auth_client.post("/rag/query", json={"question": "Is a high potassium level dangerous?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["abstained"] is False
    assert body["citations"]
    assert body["citations"][0]["chunk_id"] == "hyperkalemia"
    assert "NON-DIAGNOSTIC" in body["disclaimer"].upper() or "educational" in body["disclaimer"]


def test_rag_query_abstains_out_of_domain(auth_client):
    r = auth_client.post("/rag/query", json={"question": "What is the capital of France?"})
    assert r.status_code == 200
    assert r.json()["insufficient_evidence"] is True


def test_rag_query_grounded_on_report(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    report_id = up.json()["report_id"]
    r = auth_client.post(
        "/rag/query",
        json={"question": "What do my abnormal results mean?", "report_id": report_id},
    )
    assert r.status_code == 200
    assert r.json()["query_terms"]  # expanded with the report's abnormal analytes


def test_rag_query_unknown_report_404(auth_client):
    r = auth_client.post("/rag/query", json={"question": "anything", "report_id": "does-not-exist"})
    assert r.status_code == 404


def test_rag_requires_auth(client):
    r = client.post("/rag/query", json={"question": "x"})
    assert r.status_code in (401, 403)


# ── Phase 4: patients / trends / assistant ──────────────────────────────────
def _upload_text(auth_client, text: str, patient_id: str):
    return auth_client.post(
        "/reports/upload",
        files={"file": ("r.txt", text.encode(), "text/plain")},
        data={"patient_id": patient_id},
    )


def test_patient_trends_endpoint(auth_client):
    hi = "Age: 54\nSex: Male\nCollected: 01/10/2026\nHemoglobin | 11.0 | g/dL | 13.5-17.5\n"
    lo = "Age: 54\nSex: Male\nCollected: 03/10/2026\nHemoglobin | 9.0 | g/dL | 13.5-17.5\n"
    _upload_text(auth_client, hi, "pt-trend")
    _upload_text(auth_client, lo, "pt-trend")

    r = auth_client.get("/patients/pt-trend/trends")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["n_reports"] == 2
    hgb = next(a for a in body["analytes"] if a["analyte"] == "hemoglobin")
    assert hgb["direction"] == "worsening"
    assert len(hgb["points"]) == 2


def test_patient_trends_missing_404(auth_client):
    assert auth_client.get("/patients/nobody/trends").status_code == 404


def test_assistant_ask_summary(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    rid = up.json()["report_id"]
    r = auth_client.post(
        "/assistant/ask",
        json={"question": "What do my abnormal results mean?", "report_id": rid},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["intent"] == "summary"
    assert body["tool_trace"]
    assert "DIAGNOSIS" in body["disclaimer"].upper()


def test_assistant_ask_education_cited(auth_client):
    r = auth_client.post("/assistant/ask", json={"question": "What is hyperkalemia?"})
    assert r.status_code == 200
    body = r.json()
    assert body["intent"] == "education"
    assert body["citations"]


def test_assistant_requires_auth(client):
    assert client.post("/assistant/ask", json={"question": "x"}).status_code in (401, 403)


# ── Phase 5: imaging ────────────────────────────────────────────────────────
def _fake_png(w=256, h=256) -> bytes:
    return (
        b"\x89PNG\r\n\x1a\n"
        + b"\x00\x00\x00\x0dIHDR"
        + w.to_bytes(4, "big")
        + h.to_bytes(4, "big")
        + b"\x08\x02\x00\x00\x00\x00\x00\x00\x00"
    )


def test_image_analyze_abstains(auth_client):
    r = auth_client.post(
        "/images/analyze",
        files={"file": ("cxr.png", _fake_png(), "image/png")},
        data={"modality": "chest_xray"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["abstained"] is True
    assert body["findings"] == []
    assert body["quality"]["width"] == 256
    assert body["saliency"]["available"] is False


def test_image_analyze_fuses_with_report(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    rid = up.json()["report_id"]
    r = auth_client.post(
        "/images/analyze",
        files={"file": ("cxr.png", _fake_png(), "image/png")},
        data={"modality": "chest_xray", "report_id": rid},
    )
    assert r.status_code == 200
    assert r.json()["fusion"]["report_id"] == rid


def test_image_analyze_requires_auth(client):
    r = client.post("/images/analyze", files={"file": ("x.png", _fake_png(), "image/png")})
    assert r.status_code in (401, 403)


# ── Phase 6: platform / compliance ──────────────────────────────────────────
def test_metrics_endpoint(client):
    client.get("/health")  # generate a request to count
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "mediai_http_requests_total" in r.text
    assert "mediai_uptime_seconds" in r.text


def test_security_headers_present(client):
    r = client.get("/health")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    assert "Strict-Transport-Security" in r.headers


def test_report_fhir_export(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    rid = up.json()["report_id"]
    r = auth_client.get(f"/reports/{rid}/fhir")
    assert r.status_code == 200
    assert r.json()["resourceType"] == "Bundle"


def test_report_hl7_export(auth_client):
    with open(SAMPLE, "rb") as f:
        up = auth_client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    rid = up.json()["report_id"]
    r = auth_client.get(f"/reports/{rid}/hl7")
    assert r.status_code == 200
    assert r.text.startswith("MSH|")


def test_right_to_erasure(auth_client):
    hi = "Age: 54\nSex: Male\nHemoglobin | 11.0 | g/dL | 13.5-17.5\n"
    _upload_text(auth_client, hi, "pt-erase")
    _upload_text(auth_client, hi, "pt-erase")
    # Erase the whole patient.
    r = auth_client.delete("/patients/pt-erase")
    assert r.status_code == 200
    assert r.json()["erased"] == 2
    # Now no reports remain.
    assert auth_client.get("/patients/pt-erase/trends").status_code == 404


def test_audit_requires_admin(auth_client):
    # Demo user is a clinician, not admin → 403.
    assert auth_client.get("/admin/audit").status_code == 403


def test_audit_visible_to_admin(client):
    from app.config import get_settings
    from app.core.security import CurrentUser, create_access_token

    settings = get_settings()
    admin = CurrentUser(subject="admin@example.com", role="admin", tenant=settings.demo_tenant)
    token = create_access_token(admin, settings)
    client.headers.update({"Authorization": f"Bearer {token}"})
    # Generate an auditable action.
    with open(SAMPLE, "rb") as f:
        client.post("/reports/upload", files={"file": ("s.txt", f, "text/plain")})
    r = client.get("/admin/audit")
    assert r.status_code == 200
    assert any(e["action"] == "report.create" for e in r.json())
