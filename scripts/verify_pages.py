"""Compare the seven immutable source files with the pushed tree and live Pages."""
import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener, Request

if __package__:
    from .market_clock import report, snapshot_issue
else:
    from market_clock import report, snapshot_issue

FILES = ("index.html", "data/latest.json", "data/history_oos.csv",
         "data/history_oos_runs.csv", "data/buy_signal_validation.json",
         "data/sell_rule_validation.json", "data/rule_recalibration.json")
TARGETS = ("gozous/market-dca-assistant-pages-staging", "gozous/market-dca-assistant")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def live_read(url, limit):
    request = Request(url, headers={"Cache-Control": "no-cache", "Accept-Encoding": "identity"})
    with build_opener(NoRedirect).open(request, timeout=6) as response:
        if response.status != 200:
            raise OSError("Pages not ready")
        return response.read(limit + 1)


def verify_live(files, repo, read=live_read):
    if repo not in TARGETS:
        raise ValueError("unknown Pages repository")
    base = "https://gozous.github.io/" + repo.split("/")[1] + "/"
    for name in FILES:
        source = files[name]
        url = base + ("" if name == "index.html" else name)
        if hashlib.sha256(read(url, len(source))).digest() != hashlib.sha256(source).digest():
            raise ValueError("live mismatch: " + name)


def verify_tree(files, site):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(site), *args])
    if set(git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines()) != set(FILES) | {".nojekyll"}:
        raise ValueError("unexpected target tree")
    for name in FILES:
        if git("show", "HEAD:" + name) != files[name]:
            raise ValueError("target commit mismatch: " + name)
    head = git("rev-parse", "HEAD").decode().strip()
    if git("ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0].decode() != head:
        raise ValueError("remote main differs from checked target")
    report(f"Pages main {head} · 7/7 source files matched")


def live_targets(target, source_repo, publishing):
    """Until cutover, native Pages and the separate staging site are both in use."""
    staging, production = TARGETS
    if target == staging and source_repo == production and publishing:
        return staging, production
    return (target,)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", choices=TARGETS, required=True)
    parser.add_argument("--source", type=Path, default=Path("docs"))
    parser.add_argument("--site", type=Path)
    args = parser.parse_args()
    files = {name: (args.source / name).read_bytes() for name in FILES}
    payload = json.loads(files["data/latest.json"])
    problem = snapshot_issue(payload, datetime.now(timezone.utc))
    if problem:
        raise SystemExit(problem)
    if args.site:
        verify_tree(files, args.site)
    deadline = time.monotonic() + (240 if args.site else 30)
    for repo in live_targets(args.repo, os.getenv("GITHUB_REPOSITORY"), bool(args.site)):
        while True:
            try:
                verify_live(files, repo)
                break
            except (OSError, ValueError) as error:
                if time.monotonic() >= deadline:
                    detail = str(error) if isinstance(error, ValueError) else type(error).__name__
                    report(f"::error::Live verification failed for {repo} · {detail}")
                    raise
                time.sleep(10)
        report(f"Live Pages 7/7 SHA-256 matched · {repo} · {payload['price_snapshot']['sp500_date']} · {payload['generated_at_utc']}")


if __name__ == "__main__":
    main()
