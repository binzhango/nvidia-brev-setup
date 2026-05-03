#!/usr/bin/env python3
"""Download model artifacts from Hugging Face into a local cache directory."""

from __future__ import annotations

import argparse

from huggingface_hub import snapshot_download


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--local-dir", required=True)
    parser.add_argument("--token", default="")
    parser.add_argument("--ignore-pattern", action="append", default=[])
    return parser


def main() -> int:
    args = build_parser().parse_args()
    snapshot_download(
        args.model_id,
        local_dir=args.local_dir,
        token=args.token or None,
        ignore_patterns=args.ignore_pattern or None,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
