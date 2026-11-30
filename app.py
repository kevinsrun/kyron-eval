"""Vercel entrypoint. Local CLI and voice launchers retain their original apps."""

from pathlib import Path

from kyron_eval.hosted import create_hosted_app

app = create_hosted_app(Path(__file__).parent)
