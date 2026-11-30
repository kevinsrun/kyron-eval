"""Deployment compatibility: bundled archives, no local integration connections."""

import json

from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from kyron_eval.web import create_app


def create_hosted_app(bundle_root):
    archive = bundle_root / "hosted_artifacts"
    if not (archive / "manifest.json").exists():
        raise RuntimeError("Build the audited hosted bundle before starting the hosted app")
    app = create_app(archive, hosted=True)
    templates = app.state.templates

    @app.middleware("http")
    async def hosted_boundaries(request, call_next):
        origin = request.headers.get("origin")
        from urllib.parse import urlsplit

        if request.method == "POST" and origin and urlsplit(origin).netloc != request.url.netloc:
            return JSONResponse(
                {"detail": "Cross-origin writes are not permitted"}, status_code=403
            )
        length = request.headers.get("content-length", "0")
        if not length.isdecimal() or int(length) > 65536:
            return JSONResponse({"detail": "Request body exceeds hosted limits"}, status_code=413)
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "same-origin",
                "Permissions-Policy": "microphone=(), camera=(), geolocation=()",
                "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                "connect-src 'self'; object-src 'none'; frame-ancestors 'none'",
            }
        )
        return response

    @app.get("/api/hosted/manifest")
    def manifest():
        return json.loads((archive / "manifest.json").read_text())

    @app.get("/voice-demo")
    def archived_voice():
        runs = app.state.store.list()["runs"]
        run = next(r for r in runs if "VOICE" in r["variants"])
        return RedirectResponse("/runs/" + run["id"], status_code=307)

    @app.get("/appointments", response_class=HTMLResponse)
    def archived_appointments(request: Request):
        evidence = json.loads((archive / "booking-proof.json").read_text())
        rows = evidence["independent_readback"]["data"]["bookings"]
        return templates.TemplateResponse(
            request=request,
            name="hosted_evidence.html",
            context={
                "title": "Archived appointment verification",
                "evidence": evidence,
                "appointments": rows,
                "document": None,
            },
        )

    @app.get("/architecture", response_class=HTMLResponse)
    def architecture(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="hosted_evidence.html",
            context={
                "title": "Architecture and interview guide",
                "evidence": None,
                "appointments": [],
                "document": (bundle_root / "docs" / "hosted-interview.md").read_text(),
            },
        )

    return app
