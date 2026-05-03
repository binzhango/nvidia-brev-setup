"""Command line wrapper for the Brev vLLM setup scripts."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path


DEFAULT_WORKSPACE_DIR = "/workspace"
DEFAULT_MODEL_ID = "Qwen/Qwen2.5-7B-Instruct"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def user_base() -> Path:
    return Path(site_user_base())


def site_user_base() -> str:
    try:
        import site

        return site.getuserbase()
    except Exception:
        return str(Path.home() / ".local")


def candidate_bundle_roots() -> list[Path]:
    env_root = os.environ.get("BREV_VLLM_BUNDLE_ROOT")
    prefix = Path(sys.prefix)
    data = Path(sysconfig.get_path("data") or sys.prefix)

    candidates = [
        Path(env_root) if env_root else None,
        repo_root() / "brev-vllm-base",
        Path.cwd() / "brev-vllm-base",
        Path(DEFAULT_WORKSPACE_DIR) / "brev-vllm-base",
        Path.home() / "brev-vllm-base",
        data / "share" / "brev-vllm-setup" / "brev-vllm-base",
        prefix / "share" / "brev-vllm-setup" / "brev-vllm-base",
        user_base() / "share" / "brev-vllm-setup" / "brev-vllm-base",
    ]
    return [candidate for candidate in candidates if candidate is not None]


def find_bundle_root() -> Path:
    for candidate in candidate_bundle_roots():
        if (
            (candidate / "setup.sh").is_file()
            and (candidate / "assets").is_dir()
            and (candidate / "scripts").is_dir()
        ):
            return candidate

    searched = "\n".join(f"  - {path}" for path in candidate_bundle_roots())
    raise SystemExit(
        "Could not locate brev-vllm-base assets.\n"
        "Set BREV_VLLM_BUNDLE_ROOT to the directory containing setup.sh, assets/, and scripts/.\n"
        f"Searched:\n{searched}"
    )


def run(command: list[str], *, env: dict[str, str] | None = None) -> int:
    merged_env = os.environ.copy()
    if env:
        merged_env.update({key: value for key, value in env.items() if value is not None})

    try:
        return subprocess.run(command, env=merged_env, check=False).returncode
    except FileNotFoundError as exc:
        raise SystemExit(f"Command not found: {exc.filename}") from exc


def workspace_script(workspace_dir: str, name: str) -> Path:
    return Path(workspace_dir) / name


def require_script(path: Path, hint: str) -> Path:
    if path.is_file():
        return path

    raise SystemExit(f"Missing script: {path}\n{hint}")


def add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace-dir", default=os.environ.get("WORKSPACE_DIR", DEFAULT_WORKSPACE_DIR))


def add_setup_options(parser: argparse.ArgumentParser) -> None:
    add_common_options(parser)
    parser.add_argument("--model-id", default=os.environ.get("MODEL_ID", DEFAULT_MODEL_ID))
    parser.add_argument("--model-cache-dir", default=os.environ.get("MODEL_CACHE_DIR"))
    parser.add_argument("--vllm-port", default=os.environ.get("VLLM_PORT", "8000"))
    parser.add_argument("--vllm-host", default=os.environ.get("VLLM_HOST", "0.0.0.0"))
    parser.add_argument("--max-model-len", default=os.environ.get("VLLM_MAX_MODEL_LEN", "8192"))
    parser.add_argument(
        "--gpu-memory-utilization",
        default=os.environ.get("VLLM_GPU_MEMORY_UTILIZATION", "0.85"),
    )
    parser.add_argument(
        "--skip-example-service",
        action="store_true",
        help="Do not stage the optional FastAPI example service.",
    )


def install(args: argparse.Namespace) -> int:
    bundle_root = find_bundle_root()
    env = {
        "BUNDLE_SUBDIR": bundle_root.name,
        "BREV_VLLM_BUNDLE_ROOT": str(bundle_root),
        "WORKSPACE_DIR": args.workspace_dir,
        "MODEL_ID": args.model_id,
        "MODEL_CACHE_DIR": args.model_cache_dir,
        "VLLM_PORT": args.vllm_port,
        "VLLM_HOST": args.vllm_host,
        "VLLM_MAX_MODEL_LEN": args.max_model_len,
        "VLLM_GPU_MEMORY_UTILIZATION": args.gpu_memory_utilization,
        "INSTALL_EXAMPLE_SERVICE": "0" if args.skip_example_service else "1",
    }
    return run(["bash", str(bundle_root / "setup.sh")], env=env)


def start(args: argparse.Namespace) -> int:
    script = require_script(
        workspace_script(args.workspace_dir, "start_vllm_server.sh"),
        "Run `brev-vllm install` first, or pass --workspace-dir if you staged files elsewhere.",
    )
    return run(["bash", str(script)])


def test(args: argparse.Namespace) -> int:
    script = require_script(
        workspace_script(args.workspace_dir, "test_setup.sh"),
        "Run `brev-vllm install` first, or pass --workspace-dir if you staged files elsewhere.",
    )
    return run(["bash", str(script)])


def smoke_test(args: argparse.Namespace) -> int:
    script = require_script(
        workspace_script(args.workspace_dir, "smoke_test_vllm.py"),
        "Run `brev-vllm install` first, or pass --workspace-dir if you staged files elsewhere.",
    )
    python = shutil.which("python3") or sys.executable
    return run([python, str(script)])


def example_service(args: argparse.Namespace) -> int:
    script = require_script(
        Path(args.workspace_dir) / "example-service" / "run.sh",
        "Run `brev-vllm install` without --skip-example-service first.",
    )
    return run(["bash", str(script)])


def curl(args: argparse.Namespace) -> int:
    model = args.model or os.environ.get("MODEL_PATH") or "/models/qwen-qwen2.5-7b-instruct"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": args.prompt}],
        "max_tokens": int(args.max_tokens),
        "temperature": float(args.temperature),
    }
    command = f"""curl -s http://localhost:{args.port}/v1/chat/completions \\
  -H "Content-Type: application/json" \\
  -d {shlex.quote(json.dumps(payload, indent=2))} | jq"""
    print(command)
    return 0


def routes(_: argparse.Namespace) -> int:
    print(
        """Useful vLLM routes on http://localhost:8000:

GET  /docs
GET  /redoc
GET  /openapi.json
GET  /health
GET  /version
GET  /metrics
GET  /load
GET  /v1/models
POST /v1/chat/completions
POST /v1/completions
POST /v1/responses
POST /v1/messages
POST /tokenize
POST /detokenize
"""
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brev-vllm",
        description="Set up and operate a vLLM server on NVIDIA Brev instances.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    install_parser = subparsers.add_parser("install", help="Run the full Brev vLLM setup.")
    add_setup_options(install_parser)
    install_parser.set_defaults(func=install)

    setup_parser = subparsers.add_parser("setup", help="Alias for install.")
    add_setup_options(setup_parser)
    setup_parser.set_defaults(func=install)

    start_parser = subparsers.add_parser("start", help="Start the staged vLLM server.")
    add_common_options(start_parser)
    start_parser.set_defaults(func=start)

    test_parser = subparsers.add_parser("test", help="Run setup validation checks.")
    add_common_options(test_parser)
    test_parser.set_defaults(func=test)

    smoke_parser = subparsers.add_parser("smoke-test", help="Run the Python vLLM smoke test.")
    add_common_options(smoke_parser)
    smoke_parser.set_defaults(func=smoke_test)

    example_parser = subparsers.add_parser("example-service", help="Start the optional FastAPI proxy.")
    add_common_options(example_parser)
    example_parser.set_defaults(func=example_service)

    curl_parser = subparsers.add_parser("curl", help="Print a sample curl command for vLLM.")
    curl_parser.add_argument("--port", default=os.environ.get("VLLM_PORT", "8000"))
    curl_parser.add_argument("--model", default=None)
    curl_parser.add_argument(
        "--prompt",
        default="Say hello in one sentence and confirm vLLM is working.",
    )
    curl_parser.add_argument("--max-tokens", default="80")
    curl_parser.add_argument("--temperature", default="0.2")
    curl_parser.set_defaults(func=curl)

    routes_parser = subparsers.add_parser("routes", help="Print common vLLM routes.")
    routes_parser.set_defaults(func=routes)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
