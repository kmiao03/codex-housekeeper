"""Find archived Codex chats by saved title. Reads only thread listings."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import itertools
import json
import shutil
import subprocess
import sys
import threading
import unicodedata
from urllib.parse import quote


class SearchError(Exception):
    pass


@contextmanager
def app_server():
    """One local stdio connection. Never start a model turn or expose server logs."""
    codex = shutil.which("codex")
    if not codex:
        raise SearchError("Codex CLI is not on PATH")
    proc = subprocess.Popen([codex, "app-server", "--stdio"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    ids = itertools.count(1)
    timeout = threading.Timer(45, proc.kill)
    timeout.start()

    def send(message):
        proc.stdin.write(json.dumps(message).encode() + b"\n")
        proc.stdin.flush()

    def request(method, params):
        if method not in ("initialize", "thread/list"):
            raise SearchError("Unsupported request")
        rid = next(ids)
        send({"method": method, "id": rid, "params": params})
        for line in proc.stdout:
            reply = json.loads(line)
            if reply.get("id") != rid or "method" in reply:
                continue
            if not isinstance(reply.get("result"), dict):
                raise SearchError(f"Codex rejected {method}")
            return reply["result"]
        raise SearchError("Local Codex server stopped or timed out")

    try:
        request("initialize", {"clientInfo": {"name": "housekeeper", "version": "0.5.0"},
                               "capabilities": {"experimentalApi": True}})
        send({"method": "initialized", "params": {}})
        yield request
    finally:
        timeout.cancel()
        try:
            proc.stdin.close()
            proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()
            proc.wait()
        proc.stdout.close()


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def search(request, query, limit=10):
    """Match against saved titles only. Rank exact, phrase, then all fragments."""
    query = normalize(query)
    if not query or len(query) > 256:
        raise ValueError("Enter 1–256 characters of a chat title")
    parts = query.split()
    params = {"archived": True, "currentAccountOnly": True, "useStateDbOnly": True,
              "modelProviders": [], "sortKey": "updated_at", "limit": 100}
    matches = {}
    seen = set()
    partial = False
    for _ in range(100):
        page = request("thread/list", params.copy())
        for row in page["data"]:
            title = row.get("name")
            if not title:
                continue
            name = normalize(title)
            if not all(word in name for word in parts):
                continue
            rank = 2 if name == query else int(query in name)
            tid = row["id"]
            updated = row.get("updatedAt") or 0
            matches[tid] = (rank, updated, title)
        cursor = page.get("nextCursor")
        if not cursor:
            break
        if cursor in seen:
            partial = True
            break
        seen.add(cursor)
        params["cursor"] = cursor
    else:
        partial = True

    ordered = sorted(matches.items(), key=lambda pair: pair[1][:2], reverse=True)
    results = []
    for tid, (_, updated, title) in ordered[:limit]:
        date = datetime.fromtimestamp(updated, timezone.utc).date().isoformat() if updated else None
        results.append({"title": title, "updatedUTC": date,
                        "link": "codex://threads/" + quote(tid, safe="")})
    return {"matches": results, "count": len(matches), "partial": partial}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="One or more fragments of the archived title")
    parser.add_argument("--limit", type=int, choices=range(1, 51), default=10, metavar="1..50")
    args = parser.parse_args()
    if not 1 <= len(normalize(args.query)) <= 256:
        parser.error("Enter 1–256 characters of a chat title")
    with app_server() as request:
        result = search(request, args.query, args.limit)
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except SearchError as exc:
        sys.exit(f"Housekeeper: {exc}. Try the desktop history tools.")
    except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
        sys.exit("Housekeeper: local search unavailable. Try the desktop history tools.")
