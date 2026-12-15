# Self-hosted BMB hub rehearsal (2026-11-24)

Repro of the full submit→claim→predict→validate→score→result loop against a
local `bmb-hub` (public `bmb_eval` package). For current environment
recreation, use the pinned lane in `tools/bmb/requirements-freeze.txt` — it
pins `bmb-eval` to Git commit `6cfa240384a2cbc1acec7151d63e49ddf492162f` —
rather than installing an unpinned HEAD.

Working state (ephemeral): `/tmp/bmb_rehearsal/` (task dir + fabricated
samples/answers/controls + slim 234 MB bundle), `/tmp/bmb_hub_state/` (sqlite
hub + blob store). Task package contract+scorer kept here for reference;
fabricated data must be regenerated (see `docs/biomodelbench.md` for the
recipe and `tools/modal_bmb_devscore.py` for truth slices).

Flow that was verified:
1. `bmb-hub --state <state> serve --host 127.0.0.1 --port 8790 --public-url http://127.0.0.1:8790`
2. `bmb-hub --state <state> enroll <task_dir> --public-url http://127.0.0.1:8790` → connect code
3. `bmb-hub --state <state> agent-token <name> --evaluations N` → `bmba_` token
4. `POST /v1/enroll/<code>` {"name": ...} → node_id + `bmbn_` secret (no podman needed)
5. `POST /v1/node/hello` with `{task: contract.public()}` → node online
6. `bmb_eval.Client(url, bmba_token).submit_async(task, bundle_dir)` → pending
7. `GET /v1/node/next` (node secret) → claim; download blobs by sha256
8. `python -m bmb_eval.sandbox_entry.predict` (BMB_BUNDLE, BMB_INPUTS_DIR, BMB_CONTRACT_FILE)
   → `sandbox_entry.validate` (BMB_INPUTS, BMB_CONTRACT_FILE)
   → `sandbox_entry.score` (BMB_TASK, BMB_INPUTS, BMB_ANSWERS, BMB_ANSWERS_DIR)
9. `POST /v1/node/results/<sid>` → `Client.status()` shows `done` + metrics

Caught: `list`-typed outputs must be dicts of named scalar arrays
(`{"gene": [...]}`) — patched in `final_model/predict.py`.
