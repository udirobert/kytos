#!/usr/bin/env python3
"""kytos probe — can the AGH Dallas RTX 6000 (Turing, SM 7.5) serve or compute E4B?

Written 2026-11-23 by kytos against the basanos workspace (read-only) on
RTX6000-mwtqf2t0. Three attempts, each recorded separately:

  A. vLLM with --attention-backend FLEX_ATTENTION
     vLLM 0.19.1 has no XFORMERS backend (V1 dropped it; there is no
     xformers_attn.py). The model forces TRITON_ATTN because Gemma4 has
     heterogeneous head dims, and that Triton kernel asks for 98304 B of
     shared memory per block against a 65536 B/SM Turing limit.
     FLEX_ATTENTION is the only other backend that could accept this model.

  B. vLLM with --attention-backend FLASH_ATTN  (expected to be rejected:
     FlashAttention-2 needs SM 8.0+)

  C. plain transformers generate, base model and main_lora adapter.
     This separates "the official serving stack cannot run here" from
     "the card cannot compute the model". FP16 only: Turing has no bf16.

Every attempt is bounded by `timeout`. Output is JSON lines on stdout and a
copy per stage under this run directory.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RUN = Path(__file__).resolve().parent
MODEL = Path.home() / "gemma-dallas/model"
ADAPTER = Path.home() / "e4b-export-check.aqMOQcor"
PORT = 8011
BASE = f"http://127.0.0.1:{PORT}"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_status",
            "description": "Return the status of a named service.",
            "parameters": {
                "type": "object",
                "properties": {"service": {"type": "string"}},
                "required": ["service"],
            },
        },
    }
]

PROMPT = "Use the get_status tool to check the service named 'api'. Reply with the tool call only."


def log(stage: str, **kw) -> None:
    rec = {"ts": round(time.time(), 1), "stage": stage, **kw}
    line = json.dumps(rec)
    print(line, flush=True)
    with open(RUN / "probe.jsonl", "a") as fh:
        fh.write(line + "\n")


def http(path: str, payload=None, timeout=120):
    url = BASE + path
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def wait_health(deadline_s: int, proc=None) -> bool:
    """Poll /health, but stop as soon as the server process has died."""
    t0 = time.time()
    while time.time() - t0 < deadline_s:
        if proc is not None and proc.poll() is not None:
            return False
        try:
            http("/health", timeout=5)
            return True
        except Exception:
            time.sleep(5)
    return False


def serve_cmd(backend: str) -> list[str]:
    return [
        "timeout",
        "1500",
        sys.executable,
        "-m",
        "vllm.entrypoints.openai.api_server",
        "--model",
        str(MODEL),
        "--served-model-name",
        "gemma-4-e4b-it-qat-w4a16-ct",
        "--dtype",
        "float16",
        "--max-model-len",
        "8192",
        "--max-num-seqs",
        "1",
        "--gpu-memory-utilization",
        "0.85",
        "--enforce-eager",
        "--enable-lora",
        "--lora-modules",
        f"main_lora={ADAPTER}",
        "--enable-auto-tool-choice",
        "--tool-call-parser",
        "gemma4",
        "--reasoning-parser",
        "gemma4",
        "--hf-overrides",
        '{"architectures":["Gemma4ForCausalLM"],"model_type":"gemma4"}',
        "--attention-backend",
        backend,
        "--host",
        "127.0.0.1",
        "--port",
        str(PORT),
    ]


def attempt_vllm(backend: str) -> dict:
    name = f"vllm_{backend.lower()}"
    logf = open(RUN / f"{name}.log", "w")
    env = dict(os.environ, VLLM_CACHE_ROOT=str(RUN / "vllm-cache"))
    (RUN / "vllm-cache").mkdir(exist_ok=True)
    log("start", attempt=name, cmd=" ".join(serve_cmd(backend)))
    proc = subprocess.Popen(
        serve_cmd(backend),
        stdout=logf,
        stderr=subprocess.STDOUT,
        env=env,
        preexec_fn=os.setsid,
    )
    try:
        if not wait_health(900, proc):
            tail = (RUN / f"{name}.log").read_text()[-1500:]
            log("health_fail", attempt=name, tail=tail)
            return {"attempt": name, "served": False, "tail": tail}
        log("healthy", attempt=name)
        out = {}
        for served in ("gemma-4-e4b-it-qat-w4a16-ct", "main_lora"):
            body = {
                "model": served,
                "messages": [{"role": "user", "content": PROMPT}],
                "tools": TOOLS,
                "tool_choice": "auto",
                "max_tokens": 256,
                "temperature": 0,
            }
            try:
                out[served] = http("/v1/chat/completions", body, timeout=300)
                choice = out[served]["choices"][0]["message"]
                log(
                    "completion",
                    attempt=name,
                    model=served,
                    content=(choice.get("content") or "")[:300],
                    tool_calls=choice.get("tool_calls"),
                )
            except urllib.error.HTTPError as exc:
                body_txt = exc.read().decode()[:800]
                log("http_error", attempt=name, model=served, code=exc.code, body=body_txt)
                out[served] = {"error": body_txt}
            except Exception as exc:  # noqa: BLE001
                log("error", attempt=name, model=served, err=str(exc)[:400])
                out[served] = {"error": str(exc)[:400]}
        return {"attempt": name, "served": True, "responses": out}
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:  # noqa: BLE001
            pass
        proc.wait(timeout=120)
        logf.close()
        log("stopped", attempt=name)


def attempt_transformers() -> dict:
    """Plain HF generate: does the card compute E4B, and does the adapter fire?"""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    log("start", attempt="transformers")
    tok = AutoTokenizer.from_pretrained(str(MODEL))
    model = AutoModelForCausalLM.from_pretrained(
        str(MODEL),
        dtype=torch.float16,
        device_map={"": 0},
        attn_implementation="eager",
    )
    model.eval()

    def run(tag: str, with_adapter: bool) -> dict:
        m = model
        if with_adapter:
            from peft import PeftModel

            m = PeftModel.from_pretrained(model, str(ADAPTER))
            m.eval()
        msgs = [{"role": "user", "content": PROMPT}]
        text = tok.apply_chat_template(
            msgs,
            tokenize=False,
            add_generation_prompt=True,
            tools=TOOLS,
        )
        ids = tok(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = m.generate(
                **ids,
                max_new_tokens=192,
                do_sample=False,
                pad_token_id=tok.eos_token_id,
            )
        gen = tok.decode(out[0][ids["input_ids"].shape[1] :], skip_special_tokens=False)
        clip = out[0][ids["input_ids"].shape[1] :]
        log(
            "generate",
            attempt="transformers",
            tag=tag,
            text=gen[:500],
            has_tool_name="get_status" in gen,
            tokens=int(clip.shape[0]),
            any_nan=bool(torch.isnan(out).any()),
        )
        return {"tag": tag, "text": gen, "has_tool_name": "get_status" in gen}

    res = {"base": run("base", False)}
    try:
        res["lora"] = run("main_lora", True)
    except Exception as exc:  # noqa: BLE001
        log("lora_error", err=str(exc)[:400])
        res["lora"] = {"error": str(exc)[:400]}
    return {"attempt": "transformers", "served": None, "responses": res}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    results = []
    if which in ("all", "flex"):
        results.append(attempt_vllm("FLEX_ATTENTION"))
    if which in ("all", "flash"):
        results.append(attempt_vllm("FLASH_ATTN"))
    if which in ("all", "tf"):
        results.append(attempt_transformers())
    (RUN / "result.json").write_text(json.dumps(results, indent=2, default=str))
    log("done", n=len(results))


if __name__ == "__main__":
    main()
