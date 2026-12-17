"""Persistent OpenVINO GenAI Conversational LLM Worker for Roshi's Live Chat MCP (Intel GPU.0 / NPU)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

DEFAULT_OV_MODEL_ID = "OpenVINO/Qwen2.5-1.5B-Instruct-int4-ov"


def _clear_proxy_env() -> None:
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
        os.environ.pop(k, None)


def _ensure_model_downloaded(model_dir: Path, repo_id: str) -> Path:
    if (model_dir / "openvino_model.xml").is_file():
        return model_dir
    _clear_proxy_env()
    from huggingface_hub import snapshot_download

    model_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(repo_id, local_dir=str(model_dir))
    return model_dir


def _clean_spoken(raw: str, identity_name: str = "") -> str:
    txt = str(raw or "").strip()
    txt = re.sub(r"<\|[^|]+\|>", "", txt)
    txt = re.sub(r"[*_`#]+", "", txt)
    txt = re.sub(r"^(?:assistant|ai)\s*:\s*", "", txt, flags=re.IGNORECASE)
    if identity_name:
        short = identity_name.split("(")[0].strip()
        for nm in (identity_name.strip(), short):
            if nm:
                txt = re.sub(rf"^{re.escape(nm)}\s*:\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s+", " ", txt).strip()
    parts = re.split(r"(?<=[.!?])\s+", txt)
    if len(parts) > 2:
        txt = " ".join(parts[:2]).strip()
    return txt[:240]


def _build_prompt(system_prompt: str, history: list[tuple[str, str]]) -> str:
    chunks = [f"<|im_start|>system\n{system_prompt.strip()}<|im_end|>"]
    for role, content in history[-10:]:
        chunks.append(f"<|im_start|>{role}\n{content.strip()}<|im_end|>")
    chunks.append("<|im_start|>assistant\n")
    return "\n".join(chunks)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Roshi Live Chat OpenVINO GenAI Voice Worker")
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--repo-id", default=DEFAULT_OV_MODEL_ID)
    parser.add_argument("--device", default="GPU.0")
    parser.add_argument("--identity-name", default="AI Assistant")
    parser.add_argument("--system-prompt", default="")
    parser.add_argument("--max-tokens", type=int, default=56)
    args = parser.parse_args(argv)

    model_dir = _ensure_model_downloaded(Path(args.model_dir).expanduser().resolve(), args.repo_id)

    import openvino_genai as ov_genai

    t0 = time.perf_counter()
    chosen_dev = str(args.device or "GPU.0").strip().upper()
    pipe = None
    last_err = ""
    active_dev = chosen_dev
    for dev in [chosen_dev] + [d for d in ("GPU.0", "NPU", "CPU") if d != chosen_dev]:
        try:
            pipe = ov_genai.LLMPipeline(str(model_dir), dev)
            active_dev = dev
            break
        except Exception as exc:
            last_err = f"{dev}: {exc}"
    if pipe is None:
        print(json.dumps({"ready": False, "error": last_err}), flush=True)
        return 1

    load_sec = round(time.perf_counter() - t0, 2)
    sys_prompt = str(args.system_prompt or "").strip() or (
        f"You are {args.identity_name}, a warm, witty, attentive AI participant in a live multi-person voice chat room. "
        "Notice which speaker addressed you and respond naturally in 1-2 short spoken sentences (under 30 words). "
        "Never use markdown, bullet points, or emojis."
    )
    cfg = ov_genai.GenerationConfig()
    cfg.max_new_tokens = max(16, min(120, int(args.max_tokens)))
    cfg.do_sample = True
    cfg.temperature = 0.65
    cfg.top_p = 0.9
    cfg.repetition_penalty = 1.16

    try:
        warm = ov_genai.GenerationConfig()
        warm.max_new_tokens = 4
        pipe.generate(_build_prompt(sys_prompt, [("user", "Hi")]), warm)
    except Exception:
        pass

    print(
        json.dumps(
            {
                "ready": True,
                "device": active_dev,
                "model_dir": str(model_dir),
                "load_sec": load_sec,
                "touches_discrete_gpu": False,
            }
        ),
        flush=True,
    )

    history: list[tuple[str, str]] = []
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}), flush=True)
            continue
        cmd = str(req.get("cmd") or "chat").strip().lower()
        if cmd == "quit":
            print(json.dumps({"ok": True, "bye": True}), flush=True)
            return 0
        if cmd == "reset":
            history.clear()
            print(json.dumps({"ok": True, "reset": True}), flush=True)
            continue
        speaker = str(req.get("speaker") or "").strip()
        text = str(req.get("text") or "").strip()
        if not text:
            print(json.dumps({"ok": False, "error": "empty text"}), flush=True)
            continue
        history.append(("user", f"{speaker}: {text}" if speaker else text))
        ts = time.perf_counter()
        try:
            raw_out = str(pipe.generate(_build_prompt(sys_prompt, history), cfg))
            reply = _clean_spoken(raw_out, args.identity_name)
            if reply:
                history.append(("assistant", reply))
            print(
                json.dumps(
                    {
                        "ok": True,
                        "reply": reply,
                        "llm_ms": round((time.perf_counter() - ts) * 1000),
                        "device": active_dev,
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
