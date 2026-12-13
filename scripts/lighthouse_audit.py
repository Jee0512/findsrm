"""Run Google Lighthouse against a live FindSRM server and record results/lighthouse.{json,md}.

Usage:
    python scripts/lighthouse_audit.py --port 8001
"""
import argparse
from datetime import datetime, timezone
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def _find_chrome():
    for p in CHROME_CANDIDATES:
        if os.path.isfile(p):
            return p
    return shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")


def parse_lighthouse_report(raw_json, url="http://127.0.0.1:8001", form_factor="mobile"):
    """Extract clean category scores and key web vitals from Lighthouse JSON output."""
    cats = {}
    for key in ("performance", "accessibility", "best-practices", "seo"):
        entry = (raw_json.get("categories") or {}).get(key) or {}
        if entry.get("score") is not None:
            cats[key] = round(float(entry["score"]), 4)

    audits = raw_json.get("audits") or {}
    metrics = {}
    for metric_key in (
        "first-contentful-paint",
        "largest-contentful-paint",
        "total-blocking-time",
        "cumulative-layout-shift",
        "speed-index",
    ):
        a = audits.get(metric_key) or {}
        if a.get("displayValue"):
            metrics[metric_key] = a["displayValue"]

    return {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "status": "REAL (measured)",
        "url": url,
        "form_factor": form_factor,
        "lighthouse_version": raw_json.get("lighthouseVersion", ""),
        "categories": cats,
        "metrics": metrics,
    }


def write_lighthouse_artifacts(summary, out_dir="results"):
    """Save results/lighthouse.json and results/lighthouse.md."""
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "lighthouse.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    lines = [
        "# FindSRM Lighthouse Web Audit",
        "",
        f"_Generated: {summary['updated_at']} | URL: `{summary['url']}` | Mode: `{summary['form_factor']}`_",
        "",
        f"- **Status:** {summary['status']}",
        "",
        "| Category | Score |",
        "|---|---:|",
    ]
    for k, v in (summary.get("categories") or {}).items():
        lines.append(f"| {k} | {round(float(v) * 100)} / 100 |")

    if summary.get("metrics"):
        lines.extend(["", "## Key Web Vitals", "", "| Audit | Value |", "|---|---|"])
        for k, v in summary["metrics"].items():
            lines.append(f"| `{k}` | {v} |")

    with open(os.path.join(out_dir, "lighthouse.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _wait_health(url, timeout=30.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def run_live_audit(port=8001, preset="desktop", out_dir="results"):
    """Boot FindSRM locally on port 8001 (offline mode), run Lighthouse, and record artifacts."""
    url = f"http://127.0.0.1:{port}"
    npx_bin = "npx.cmd" if os.name == "nt" else "npx"
    if not shutil.which(npx_bin):
        raise RuntimeError("npx was not found on PATH; Node.js + npm/npx is required for Lighthouse.")

    chrome = _find_chrome()
    env = dict(os.environ)
    env["RAG_OFFLINE"] = "1"
    if chrome:
        env["CHROME_PATH"] = chrome

    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.api:app", "--host", "127.0.0.1", "--port", str(port)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        if not _wait_health(url, timeout=35.0):
            raise RuntimeError(f"Server on {url} did not become ready within 35s.")

        with tempfile.TemporaryDirectory() as tmp:
            out_json = os.path.join(tmp, "lh.json")
            cmd = [
                npx_bin,
                "--yes",
                "lighthouse",
                url,
                "--chrome-flags=--headless=new --no-sandbox --disable-gpu",
                "--output=json",
                f"--output-path={out_json}",
                "--only-categories=performance,accessibility,best-practices,seo",
                "--quiet",
            ]
            if preset == "desktop":
                cmd.append("--preset=desktop")
            res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
            if not os.path.isfile(out_json):
                raise RuntimeError(
                    f"Lighthouse failed (exit={res.returncode}): {(res.stderr or res.stdout)[-800:]}"
                )
            with open(out_json, encoding="utf-8") as f:
                raw = json.load(f)
        parsed = parse_lighthouse_report(raw, url=url, form_factor=preset)
        write_lighthouse_artifacts(parsed, out_dir=out_dir)
        return parsed
    finally:
        server.terminate()
        try:
            server.wait(timeout=8)
        except Exception:
            server.kill()


def main():
    ap = argparse.ArgumentParser(description="Run FindSRM Lighthouse audit and record scores.")
    ap.add_argument("--port", type=int, default=8001)
    ap.add_argument("--preset", choices=["desktop", "mobile"], default="desktop")
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args()
    rep = run_live_audit(port=args.port, preset=args.preset, out_dir=args.out_dir)
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
