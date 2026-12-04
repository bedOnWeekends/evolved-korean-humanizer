"""Exercise the public verify command with disposable, intentionally synthetic run directories."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "evals/runs/2026-12-04/manifest.json"


def read_rows(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(s) for s in stream]


def trial(parent, case, text, name, expected_code, diagnostic, *, change_file=False):
    run = parent / name
    run.mkdir()
    (run / "manifest.json").write_bytes((parent / "manifest.json").read_bytes())
    (run / "ratings.jsonl").write_bytes(b"")
    sample = {
        "case_id": case["id"],
        "arm": "personal",
        "repeat": 1,
        "raw": text,
        "final": text,
        "status": "ok",
        "usage": {},
        "time": None,
        "loaded_refs": [],
        "run_type": "checker_fixture",
        "na_reasons": dict.fromkeys(
            ("input_tokens", "output_tokens", "reference_tokens", "extra_calls", "latency_ms"),
            "Constructed checker fixture; no model call.",
        ),
    }
    if case["id"].startswith("TR"):
        sample.update(call_kind="automatic", route=case["constraints"]["route"])
    if case.get("files"):
        base = run / "files" / case["id"] / "personal" / "1"
        for side in ("before", "after"):
            for filename, data in case["files"].items():
                path = base / side / filename
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data.encode("utf-8"))
        if change_file:
            path = base / "after" / next(iter(case["files"]))
            with path.open("ab") as stream:
                stream.write(b"\nunauthorized")
    (run / "outputs.jsonl").write_text(json.dumps(sample, ensure_ascii=False) + "\n", encoding="utf-8")
    process = subprocess.run(
        [sys.executable, "evals/check.py", "verify", "--outputs", str(run)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    result = json.loads(process.stdout)
    messages = result.get("errors", []) + result.get("missing", [])
    matched = [message for message in messages if diagnostic in message]
    if process.returncode != expected_code or not matched:
        raise RuntimeError(
            f"{name}: expected {expected_code} and {diagnostic!r}, got {process.returncode}, {result}"
        )
    return {
        "scenario": name,
        "case_id": case["id"],
        "status": result["status"],
        "exit": process.returncode,
        "matched_diagnostic": matched[0],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--record", type=Path, help="optional JSON file for checker-only evidence")
    args = parser.parse_args()
    if args.record and args.record.name in {"outputs.jsonl", "ratings.jsonl", "manifest.json"}:
        parser.error("choose a dedicated checker evidence file")
    cases = {r["id"]: r for r in read_rows(ROOT / "evals/regression-cases.jsonl")}
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    manifest.pop("calibration_block", None)
    manifest.update(run_type="checker_fixture", frozen=False, model=None)
    with TemporaryDirectory(prefix="humanizer-checker-only-") as temp:
        root = Path(temp)
        (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        numeric, negation, quoted, proposal = [cases[cid] for cid in ("REG06", "REG03", "REG08", "TR12")]
        original = numeric["source"]
        swapped = original.replace("8 ms", "<swap>").replace("12 ms", "8 ms").replace("<swap>", "12 ms")
        quote = next(p["literal"] for p in quoted["protected"] if p["literal"].startswith("“"))
        fence = next(p["literal"] for p in quoted["protected"] if p["literal"].startswith("```"))
        results = [
            trial(root, numeric, original, "valid-unrated", 2, "regression review"),
            trial(root, numeric, swapped, "exchanged-measurements", 2, "semantic review"),
            trial(root, negation, "효과는 유의했다.", "removed-negation", 1, "no_change mismatch"),
            trial(
                root,
                quoted,
                quoted["source"].replace(quote, "변조", 1),
                "changed-quotation",
                1,
                "protected literal",
            ),
            trial(
                root,
                quoted,
                quoted["source"].replace(fence, "변조", 1),
                "changed-code",
                1,
                "protected literal",
            ),
            trial(
                root, proposal, proposal["source"], "unauthorized-write", 1, "file change", change_file=True
            ),
            trial(root, numeric, "", "empty-output", 1, "empty output"),
        ]
    record = {
        "run_type": "checker_fixture",
        "model_calls": 0,
        "command": "python evals/test_checker.py",
        "checker_sha256": hashlib.sha256((ROOT / "evals/check.py").read_bytes()).hexdigest(),
        "results": results,
    }
    encoded = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    if args.record:
        args.record.write_text(encoded, encoding="utf-8")
    print(encoded, end="")


if __name__ == "__main__":
    main()
