"""Scan full git commit history and tracked files for API keys, .env, or copyrighted raw PDFs.

Never prints or echoes matched secret values.

Usage:
    python scripts/secret_scan.py
"""
import argparse
import json
import re
import subprocess
import sys

SECRET_PATTERNS = [
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{20,}")),
    ("anthropic_api_key", re.compile(r"sk-ant-[0-9A-Za-z_-]{15,}")),
    ("gemini_env_assignment", re.compile(r"GEMINI_API_KEY[ \t]*=[ \t]*(?!YOUR_|SECRET_TEST_|FAKE_|DUMMY_|<|example|['\"]{2})[^\s#\"']{8,}")),
    ("anthropic_env_assignment", re.compile(r"ANTHROPIC_API_KEY[ \t]*=[ \t]*(?!YOUR_|SECRET_TEST_|FAKE_|DUMMY_|<|example|['\"]{2})[^\s#\"']{8,}")),
]

FORBIDDEN_PATHS_RE = re.compile(r"(?:^|/)\.env$|^data/raw_docs/.*\.pdf$", re.IGNORECASE)


def scan_text_for_secrets(text, source_label="diff"):
    """Return redacted findings for any secret pattern present in text."""
    findings = []
    for name, pat in SECRET_PATTERNS:
        for _m in pat.finditer(text or ""):
            findings.append({"pattern": name, "source": source_label, "matched": "***REDACTED***"})
    return findings


def scan_repo_history():
    """Scan all tracked files and commit diffs across the entire git history."""
    tracked = subprocess.check_output(["git", "ls-files"], text=True, errors="replace").splitlines()
    bad_tracked = [p for p in tracked if FORBIDDEN_PATHS_RE.search(p)]

    all_paths = subprocess.check_output(
        ["git", "log", "--all", "--pretty=format:", "--name-only"],
        text=True,
        errors="replace",
    ).splitlines()
    bad_history_paths = sorted({p.strip() for p in all_paths if p.strip() and FORBIDDEN_PATHS_RE.search(p.strip())})

    diff_text = subprocess.check_output(
        ["git", "log", "--all", "-p", "--no-color"],
        text=True,
        errors="replace",
    )
    secret_hits = []
    cur_commit = ""
    cur_file = ""
    for line in diff_text.splitlines():
        if line.startswith("commit "):
            cur_commit = line.split()[1][:8]
        elif line.startswith("+++ b/"):
            cur_file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for hit in scan_text_for_secrets(line[1:], source_label=f"{cur_commit}:{cur_file}"):
                secret_hits.append(hit)

    return {
        "status": "PASS" if (not bad_tracked and not bad_history_paths and not secret_hits) else "FAIL",
        "tracked_forbidden_paths": bad_tracked,
        "history_forbidden_paths": bad_history_paths,
        "secret_hits": secret_hits,
    }


def main():
    ap = argparse.ArgumentParser(description="Scan repository history for accidental secrets or raw PDFs.")
    ap.parse_args()
    res = scan_repo_history()
    print(json.dumps(res, indent=2))
    if res["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
