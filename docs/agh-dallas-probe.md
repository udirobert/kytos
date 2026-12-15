# AGH Dallas RTX 6000 — what the card can and cannot do (2026-11-23)

**Status:** probe COMPLETE. The instance/billing statement below is a
**2026-11-23 snapshot**: at that time it was still billing at **$0.966/h**
(grant, ~$49.84 of $50 unspent at the last check, deadline ~2026-11-23). The
repo does not record whether the user terminated it; do not treat this file as
current billing state.

Question: the AGH grant-funded `RTX6000-mwtqf2t0` (Dallas, Quadro RTX 6000,
Turing SM 7.5, 23,040 MiB, $0.966/h) failed a basanos E4B serving canary with
`OutOfResources: shared memory, Required: 98304, Hardware limit: 65536`. Retest
whether a different vLLM attention backend rescues it, and separate "cannot
serve" from "cannot compute".

Hardware facts read off the card: `shared_memory_per_block` **49,152 B**,
`shared_memory_per_multiprocessor` **65,536 B**, no native bf16 (FP16/FP32 only).

## Result: it computes, it cannot serve with vLLM 0.19.1

| Attempt | Outcome |
|---|---|
| `--attention-backend XFORMERS` | **not available** — vLLM 0.19.1 V1 ships no xformers backend (`v1/attention/backends/` has no `xformers_attn.py`). The earlier session's `VLLM_ATTENTION_BACKEND` env var was silently ignored ("Unknown vLLM environment variable") |
| `--attention-backend FLEX_ATTENTION` | `NotImplementedError: FlexAttention does not support kv sharing yet` |
| `--attention-backend FLASH_ATTN` | `FA2 is only supported on devices with compute capability >= 8` |
| default (forced) `TRITON_ATTN` | the original failure: kernel needs 98,304 B/block vs 49,152 B/block available |
| plain `transformers` FP16 `generate` | **works** — valid tool call in ~12 s: `<|tool_call>call:get_status{service:<|"|>api<|"|>}<tool_call|><eos>` |

**The blocker is three-legged and none of it is arithmetic:**

1. Gemma4 has heterogeneous head dims (`head_dim=256`, `global_head_dim=512`), so
   vLLM *forces* `TRITON_ATTN` — the backend is not a choice for this model.
2. That Triton attention kernel allocates 96 KiB of shared memory per block;
   Turing permits 48 KiB/block, 64 KiB/SM. Not a CLI-tunable size.
3. Every alternative is closed on this version: no xformers backend in V1,
   flex-attention cannot do kv-sharing, FlashAttention-2 requires SM 8.0+.

So a scored basanos run on this card would need a vLLM build that both supports
the Gemma4 architecture and has a Turing-capable attention path — which 0.19.1
does not have. Keep scored runs on the H100.

## Side finding

The LoRA adapter could not be attached in the plain-torch canary: `peft`
rejects `Gemma4ClippableLinear` ("only torch.nn.Linear … supported"). That is a
`peft` dispatcher gap, not a hardware limit; the earlier FP16-vs-FP32 CPU check
of all 258 LoRA projection pairs (worst relative error 4.8e-4) still stands.

## What it is (not) good for

- **kytos:** nothing. The VQCC work is kickmix/CPU, engine-v2's L2 layer is
  GBM/CPU, and Modal bills per second for any GPU burst with no idle charge. A
  24 GB Turing card adds no capability we lack.
- **basanos:** unscored dev-inference only, and $0.966/h is a bad price for the
  free Kaggle/H100 paths they already have.

**Recommendation: terminate.** The grant credit lapses regardless (deadline
~Nov 23), the one test that gates usefulness fails for stack reasons that a
config flag cannot fix, and the instance bills while idle.

## Artifacts

- `probe.jsonl` — every stage, with timings and the exact error strings.
- `result.json` — the three attempts.
- Driver: [`tools/agh_dallas_probe.py`](../tools/agh_dallas_probe.py) (reusable
  for any future rented GPU: it records backend rejections without dying, and
  proves inference separately from serving).
