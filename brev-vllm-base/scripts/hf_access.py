#!/usr/bin/env python3
"""Validate Hugging Face connectivity and model access."""

from __future__ import annotations

import argparse
import os
import sys

from huggingface_hub import HfApi
from huggingface_hub.errors import GatedRepoError
from requests.exceptions import RequestException


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    preflight = subparsers.add_parser("preflight")
    preflight.add_argument("--model-id", required=True)
    preflight.add_argument("--connectivity-model")

    verify = subparsers.add_parser("verify-token")
    verify.add_argument("--model-id", required=True)

    return parser


def get_api() -> HfApi:
    token = os.environ.get("HUGGINGFACE_HUB_TOKEN") or None
    return HfApi(token=token)


def run_preflight(model_id: str, connectivity_model: str | None) -> int:
    api = get_api()

    if connectivity_model:
        try:
            api.model_info(connectivity_model)
        except RequestException as exc:
            print("✗ Cannot reach Hugging Face from this instance.")
            print(f"  Network error: {exc}")
            return 20

    try:
        api.model_info(model_id)
        print(f"✓ Hugging Face access ready for {model_id}")
        return 0
    except GatedRepoError:
        print(f"✗ Access to {model_id} requires a Hugging Face token with approved access.")
        return 21
    except RequestException as exc:
        print(f"✗ Reached Hugging Face, but failed to verify access to {model_id}.")
        print(f"  Network error: {exc}")
        return 22


def run_verify_token(model_id: str) -> int:
    token = os.environ.get("HUGGINGFACE_HUB_TOKEN")
    if not token:
        print("✗ HUGGINGFACE_HUB_TOKEN is not set.")
        return 1

    api = HfApi(token=token)
    try:
        api.model_info(model_id)
        print(f"✓ Token access verified for {model_id}")
        return 0
    except GatedRepoError:
        print(f"✗ The provided token still does not have access to {model_id}.")
        return 1
    except RequestException as exc:
        print(f"✗ Failed to verify token with Hugging Face: {exc}")
        return 1


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "preflight":
        return run_preflight(args.model_id, args.connectivity_model)
    return run_verify_token(args.model_id)


if __name__ == "__main__":
    sys.exit(main())
