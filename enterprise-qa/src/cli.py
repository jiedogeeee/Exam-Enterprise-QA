from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .main import EnterpriseQASkill


def _configure_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main() -> None:
    _configure_stdio()

    parser = argparse.ArgumentParser(description="Run enterprise QA skill from the command line.")
    parser.add_argument("--question", required=True, help="Question to ask the enterprise QA skill.")
    parser.add_argument("--config", default="config.yaml.example", help="Path to config file.")
    args = parser.parse_args()

    app = EnterpriseQASkill(Path(args.config))
    print(app.answer_text(args.question))


if __name__ == "__main__":
    main()
