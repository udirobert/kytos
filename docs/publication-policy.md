# Publication policy — what is public, what is not, and how filing order survives

Established **2026-11-26**, after the engine-v2 work was pushed to a public repo.
It replaces the 2026 competition embargo (lifted 2026-11-19), which governed a
window that has closed.

## The position it takes

The repo is public and stays public. The argument is not secrecy — the method has
been in the code since the 2026 window — but **asymmetry**: publishing our
*finding* costs us nothing (2026 is scored and closed), while publishing the
*design of the next mechanism before we have run it* hands a well-resourced team
our plan and our gates with none of our spending. So:

| kind of artefact | state | why |
|---|---|---|
| code, generators, recipe library | **public, committed** | already public since 2026; hiding it would be theatre |
| run receipts: predictions, outcomes, falsifications | **public, committed** | this is the discipline we claim; unverifiable discipline is worth nothing |
| anchors, span tables, metric definitions | **public, committed** | ground truth for reading any number we quote |
| negative results, killed axes | **public, committed** | cheapest credibility we own, and it keeps *us* honest |
| the pre-registration of a **new mechanism before it runs** | **sealed**: digest public, text private | see below |
| proposed feature/model detail for an unshipped mechanism | **private** (`experiments/_private/`) | the one thing whose disclosure meaningfully helps a competitor |
| stores, donor pools, prepared cells, `.vcc`/`.h5ad`/`.npz` | **never committed** | `.gitignore`; volume-side. This is the actual moat |
| credentials and private third-party contact details | **never committed** | pre-commit secret scan enforces the credential half; public contact logs such as `tools/bmb/OUTREACH.md` may be committed only when the addresses are already public or intentionally publishable |

## The seal: filing order without disclosure

`tools/seal_preregistration.py` writes `experiments/_seals.jsonl` — a **tracked,
public** ledger of `{run_id, path, sha256, bytes, revision, sealed_at}`. The
content of a sealed file may sit in the gitignored `experiments/_private/`.

That gives three properties at once:

1. **Ordering is provable.** The ledger entry is committed before the compute; the
   text is revealed afterwards and anyone can check it hashes to the earlier entry.
2. **Editing is visible.** Sealing different content bumps `revision` rather than
   replacing the record, so a prediction changed mid-run shows up as an edit.
3. **Discipline still applies to private runs.** `tools/check_preregistered.py`
   refuses a run under `experiments/_private/` that has no seal, and refuses one
   whose content no longer matches its seal. The private path is not a loophole.

Verification is a single command, and it is deliberately the only thing a reader
needs:

```bash
python tools/seal_preregistration.py list     # public ledger
python tools/seal_preregistration.py verify   # local content vs seals (post-reveal)
```

## Practical rules

- A run whose mechanism is new gets `experiments/_private/<run>/PREDECLARED.md`,
  sealed before launch. Its `facts.json` and `RESULTS.md` stay public once it has
  run: outcomes are public even when designs were not.
- A run that reuses the shipped recipe stays fully public, as k207–k223 were.
- Reveal schedule: sealed text moves to its public run directory after the 2027
  results are published, and only then. Nothing is deleted — the seal is the
  promise that the text exists.
- `experiments/_private/` is local-only, so it is **backed up outside git** — a
  lost private note is unverifiable, unlike a public one. On this workstation the
  snapshots live under `~/.local/share/kytos-private/<UTC-timestamp>/` with a
  `MANIFEST.txt` of digests:

  ```bash
  # snapshot (what was done 2026-11-26T15:13Z)
  TS=$(date -u +%Y%m%dT%H%M%SZ); DEST="$HOME/.local/share/kytos-private/$TS"
  mkdir -p "$DEST" && cp -R experiments/_private/. "$DEST/"
  (cd "$DEST" && find . -type f ! -name MANIFEST.txt -print0 \
     | xargs -0 shasum -a 256 | sort -k2 > MANIFEST.txt)

  # a snapshot is trustworthy when its digests equal the public ledger
  python tools/seal_preregistration.py list
  # restore
  cp -R "$HOME/.local/share/kytos-private/<timestamp>/." experiments/_private/
  python tools/seal_preregistration.py verify      # expect: ok
  ```

  The first snapshot (`20261126T151359Z`) hashes to
  `ad679a837253e62ab54c7761d0639a41b58db3917068427e2a6d388af7e2b519`, matching the
  `sign-head` seal, so the backup is provably the sealed content.
- Git history is not rewritten. Where a document was published before this policy
  (the sign-head spec's first version, 2026-11-26), history keeps it; the policy
  governs what we add from here, and the documents say so rather than pretending
  nothing was published.
