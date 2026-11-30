"""Production build gate for the exact upload, independent of localhost services."""

import hashlib
import json
from pathlib import Path


def verify(root):
    archive = root / "hosted_artifacts"
    manifest = json.loads((archive / "manifest.json").read_text())
    expected = {entry["path"] for entry in manifest["files"]}
    observed = {str(p.relative_to(archive)) for p in archive.rglob("*") if p.is_file()}
    assert observed == expected | {"manifest.json"}, "Unexpected archive file"
    for entry in manifest["files"]:
        assert hashlib.sha256((archive / entry["path"]).read_bytes()).hexdigest() == entry["sha256"]
    assert manifest["archived_runs"] > 0 and manifest["manual_labels"] == 4
    assert not list(root.glob(".env*"))
    assert not (root / "integrations").exists()
    assert not (root / ".datasets").exists()
    assert not (root / "artifacts").exists()
    # Local Vercel builds install Linux-targeted binary dependencies. Keep this
    # hook standard-library-only so it also runs on macOS. Runtime/schema checks
    # are exercised by TestClient, Playwright and deployed smoke tests.
    runs = list((archive / "runs").glob("run-*.json"))
    assert len(runs) == manifest["archived_runs"]
    for path in runs:
        run = json.loads(path.read_text())
        assert run["synthetic"] is True and run["id"] == path.stem
        assert run["results"] and all(result["trace"]["events"] for result in run["results"])
    print(
        f"Audited hosted bundle: {manifest['archived_runs']} runs, 4 original human labels; "
        "no local services required"
    )


if __name__ == "__main__":
    verify(Path(__file__).resolve().parents[1])
