#!/usr/bin/env python3
"""Report whether the Revenue Cloud knowledge pack is fresh enough to rely on.

Cheap by design: reads the local manifest and fingerprints, and makes network
calls only to answer the two questions a local file cannot -- has the developer
guide changed, and has the org moved to a newer API version. `--offline` skips
both.

**A check that could not be completed never reports fresh.** It reports
`unknown`, says what it could not verify and why, and the overall verdict
becomes UNKNOWN. An SSL failure or an unauthenticated org is a gap in what you
know, not a clean bill of health, and silently downgrading one to "fresh" is how
a stale pack gets used with confidence.

Exit codes: 0 fresh, 1 stale, 2 no pack, 3 fresh as far as it could tell but at
least one check could not be completed.

Usage:
    python3 check_staleness.py
    python3 check_staleness.py --offline --max-age-days 120
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "rc-context-pack/0.1 (+staleness check)"

FRESH, STALE, UNKNOWN = "fresh", "STALE", "unknown"


class Report:
    """Every check lands here with a verdict, so none can be quietly dropped."""

    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []

    def add(self, area: str, verdict: str, detail: str) -> None:
        self.rows.append((area, verdict, detail))
        print(f"{area}: {detail} -> {verdict}")

    def worst(self) -> str:
        if any(v == STALE for _, v, _ in self.rows):
            return STALE
        if any(v == UNKNOWN for _, v, _ in self.rows):
            return UNKNOWN
        return FRESH

    def unknowns(self) -> list[tuple[str, str, str]]:
        return [r for r in self.rows if r[1] == UNKNOWN]


def age_days(iso: str) -> float | None:
    try:
        then = datetime.fromisoformat(iso)
    except (ValueError, TypeError):
        return None
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - then).total_seconds() / 86400


def live_api_version(alias: str) -> tuple[str | None, str | None]:
    """(version, reason it could not be read). Never raises."""
    try:
        proc = subprocess.run(
            ["sf", "org", "display", "--target-org", alias, "--json"],
            capture_output=True, text=True, timeout=60,
        )
    except FileNotFoundError:
        return None, "the Salesforce CLI (`sf`) is not on PATH"
    except subprocess.TimeoutExpired:
        return None, "`sf org display` timed out"
    out = (proc.stdout or "").strip()
    if not out:
        return None, (proc.stderr or "").strip()[:160] or "no reply from `sf org display`"
    try:
        payload = json.loads(out)
    except json.JSONDecodeError:
        return None, f"non-JSON reply from `sf org display`: {out[:120]}"
    if payload.get("status") not in (0, None) or payload.get("name") == "SfError":
        return None, str(payload.get("message") or payload.get("name"))[:160]
    version = (payload.get("result") or {}).get("apiVersion")
    if not version:
        return None, "`sf org display` returned no apiVersion"
    return str(version), None


def main() -> int:
    ap = argparse.ArgumentParser(description="Check knowledge-pack freshness.")
    ap.add_argument("--out", default="~/.claude/knowledge/revenue-cloud")
    ap.add_argument("--max-age-days", type=float, default=120.0,
                    help="roughly one Salesforce release (default 120)")
    ap.add_argument("--offline", action="store_true",
                    help="skip both network checks; they are then reported unknown")
    args = ap.parse_args()

    root = Path(os.path.expanduser(args.out))
    manifest_path = root / "MANIFEST.json"

    if not manifest_path.exists():
        print(f"MISSING: no pack at {root}")
        print("Build it: sweep_docs.py then sweep_org.py --org <alias>")
        return 2

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rep = Report()

    # ---- the docs half -----------------------------------------------------
    docs_age = age_days(manifest.get("swept_at", ""))
    if docs_age is None:
        rep.add("docs", UNKNOWN, "the manifest has no usable timestamp, so its age is unreadable")
    else:
        rep.add("docs", STALE if docs_age > args.max_age_days else FRESH,
                f"swept {docs_age:.0f} days ago")

    if manifest.get("failures"):
        rep.add("docs", STALE,
                f"{len(manifest['failures'])} source(s) failed the last sweep: "
                f"{', '.join(manifest['failures'])}")

    # ---- each fingerprinted org -------------------------------------------
    orgs_dir = root / "orgs"
    org_dirs = sorted(p for p in orgs_dir.iterdir() if p.is_dir()) if orgs_dir.exists() else []
    if not org_dirs:
        rep.add("orgs", STALE,
                "none fingerprinted, so the pack can answer product questions and nothing "
                "about a customer's org")

    for org_dir in org_dirs:
        name = org_dir.name
        fp_path = org_dir / "fingerprint.json"
        if not fp_path.exists():
            rep.add(f"orgs/{name}", STALE, "no fingerprint.json")
            continue
        fp = json.loads(fp_path.read_text(encoding="utf-8"))

        org_age = age_days(fp.get("swept_at", ""))
        enabled = [m for m, v in fp.get("modules", {}).items() if v.get("enabled")]
        if org_age is None:
            rep.add(f"orgs/{name}", UNKNOWN, "the fingerprint has no usable timestamp")
        else:
            rep.add(f"orgs/{name}", STALE if org_age > args.max_age_days else FRESH,
                    f"swept {org_age:.0f} days ago, {len(enabled)} module(s) enabled")

        # The API version the pack was built against, and whether the org moved past it.
        built = fp.get("api_version")
        if not built:
            rep.add(f"orgs/{name}/api", UNKNOWN,
                    "the fingerprint records no api_version; it predates that field, so "
                    "what it was built against cannot be read")
        elif args.offline:
            rep.add(f"orgs/{name}/api", UNKNOWN,
                    f"built against v{built}; --offline, so the org's own version was "
                    "not read")
        else:
            live, why = live_api_version(name)
            if live is None:
                rep.add(f"orgs/{name}/api", UNKNOWN,
                        f"built against v{built}; the org's version could not be read ({why})")
            elif str(live) != str(built):
                rep.add(f"orgs/{name}/api", STALE,
                        f"built against v{built}, the org now reports v{live}")
            else:
                rep.add(f"orgs/{name}/api", FRESH, f"built against v{built}, org still v{live}")

    # ---- has the guide changed under us -----------------------------------
    pdf = manifest.get("sources", {}).get("dev_guide_pdf", {})
    url = pdf.get("url")
    if not url:
        rep.add("docs/guide", UNKNOWN, "the manifest records no developer guide URL to probe")
    elif args.offline:
        rep.add("docs/guide", UNKNOWN, "--offline, so the published guide was not probed")
    else:
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as resp:
                remote_len = resp.headers.get("Content-Length")
            if remote_len and pdf.get("bytes") and int(remote_len) != int(pdf["bytes"]):
                rep.add("docs/guide", STALE,
                        f"the published PDF changed size ({pdf['bytes']:,} -> "
                        f"{int(remote_len):,} bytes)")
            elif not remote_len:
                rep.add("docs/guide", UNKNOWN,
                        "the probe returned no Content-Length, so a change cannot be ruled out")
            else:
                rep.add("docs/guide", FRESH, "the published PDF is unchanged since the sweep")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError,
                OSError) as exc:
            rep.add("docs/guide", UNKNOWN, f"the guide could not be probed ({exc})")

    # ---- the verdict -------------------------------------------------------
    print()
    worst = rep.worst()
    if worst == STALE:
        print("VERDICT: stale. Re-sweep before relying on the pack, or say plainly which "
              "parts you could not verify.")
        for area, _, detail in rep.unknowns():
            print(f"  also unverified -- {area}: {detail}")
        return 1
    if worst == UNKNOWN:
        print("VERDICT: unknown. Nothing came back stale, and at least one check could not "
              "be completed, so this is not a clean bill of health:")
        for area, _, detail in rep.unknowns():
            print(f"  {area}: {detail}")
        print("Say so when you answer from this pack, or clear the checks and run again.")
        return 3
    print("VERDICT: fresh. Every check completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
