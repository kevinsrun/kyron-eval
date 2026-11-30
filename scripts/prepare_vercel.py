"""Create an allowlisted deployment directory; never upload a workstation checkout."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SENSITIVE_KEY = re.compile(r"^(?:access_token|refresh_token|api_key|password|client_secret)$", re.I)


def assert_safe(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if SENSITIVE_KEY.fullmatch(key) and child not in (None, "", "[redacted]", "REDACTED"):
                raise ValueError("Credential-shaped field in archive: " + key)
            assert_safe(child)
    elif isinstance(value, list):
        for child in value:
            assert_safe(child)
    elif isinstance(value, str):
        if re.search(r"[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}", value):
            raise ValueError("Email address in deployment evidence; review/redact a derived copy")
        if re.search(
            r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{30,}\.)", value
        ):
            raise ValueError("Credential-shaped string in archive")


def prepare(destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    for folder in ["src"]:
        shutil.copytree(
            ROOT / folder,
            destination / folder,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    for name in ["app.py", "pyproject.toml", "uv.lock", "vercel.json"]:
        shutil.copy2(ROOT / name, destination / name)
    for name in ["scripts/verify_hosted_bundle.py", "docs/hosted-interview.md"]:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    (destination / ".python-version").write_text("3.12\n")
    (destination / ".vercelignore").write_text(
        ".env*\n**/.env*\n.vercel/\n**/__pycache__/\n**/*.pyc\n"
    )
    archive = destination / "hosted_artifacts"
    archive.mkdir()
    files = []

    def copy(source, target):
        raw = (ROOT / source).read_bytes()
        assert_safe(json.loads(raw))
        path = archive / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        files.append(
            {
                "path": target,
                "source": source,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "transformation": "NONE",
            }
        )

    tracked = subprocess.check_output(
        ["git", "ls-files", "artifacts"], cwd=ROOT, text=True
    ).splitlines()
    for source in tracked:
        relative = source.removeprefix("artifacts/")
        if relative.startswith(
            ("runs/", "labels/", "operational_audit/", "openemr/")
        ) and source.endswith(".json"):
            if (
                relative.startswith("runs/")
                and json.loads((ROOT / source).read_text()).get("synthetic") is not True
            ):
                raise ValueError("Run is not explicitly synthetic: " + source)
            copy(source, relative)
        elif (
            relative.startswith("triage-validation/")
            and Path(source).name.startswith(("benchmark-", "replay-"))
            and source.endswith(".json")
        ):
            data = json.loads((ROOT / source).read_text())
            if Path(source).name.startswith("benchmark-"):
                # The saved scorer export has IDs, labels and scores, not source
                # patient-derived context. Fail if that boundary changes.
                for row in data["rows"]:
                    if set(row) - {
                        "prefix_id",
                        "case_group_id",
                        "source_case_id",
                        "split",
                        "prediction",
                        "reference",
                        "status",
                        "undertriage",
                        "overtriage",
                        "urgent_miss",
                        "clinician_reference_agreement",
                        "clinician_disagreement",
                        "rater_missing_or_abstained",
                        "raw_prediction",
                        "raw_reference_label",
                        "evaluator_version",
                        "evidence_refs",
                        "round_id",
                    }:
                        raise ValueError("Unexpected benchmark row fields")
                metadata = json.dumps(data["dataset_manifest"], indent=2).encode() + b"\n"
                path = archive / "triage-validation/manifest.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(metadata)
                files.append(
                    {
                        "path": "triage-validation/manifest.json",
                        "source": source,
                        "sha256": hashlib.sha256(metadata).hexdigest(),
                        "transformation": "DATASET_METADATA_ONLY",
                    }
                )
            copy(source, relative)
    copy(
        "artifacts/postdeadline-booking-recovery/successful-phone-booking-97.json",
        "booking-proof.json",
    )
    manifest = {
        "mode": "HOSTED_ARCHIVES_AND_RESPONSE_ONLY_MOCK_EXECUTION",
        "source_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "files": files,
        "archived_runs": sum(f["path"].startswith("runs/") for f in files),
        "manual_labels": sum(f["path"].startswith("labels/") for f in files),
        "source_clinical_text_deployed": False,
        "private_config_deployed": False,
        "ehr_network_enabled": False,
        "voice_transport_enabled": False,
        "model_execution_enabled": False,
        "notification_dispatch_enabled": False,
        "archive_policy": (
            "Only tracked, explicitly selected, scanned JSON. Historical bytes and label hashes "
            "unchanged. No dataset source context, private raw calls, screenshots, environment "
            "files, tokens, or local services."
        ),
    }
    (archive / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    result = prepare(args.destination)
    print(json.dumps({k: result[k] for k in ["source_commit", "archived_runs", "manual_labels"]}))
