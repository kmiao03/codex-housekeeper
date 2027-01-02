"""Housekeeper CLI. The desktop skill executes verified proposals, never this process."""

import argparse
import errno
import hashlib
import http.client
import json
import os
import re
import secrets
import sys
import tempfile
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path

import naming
from naming import clean, timestamp
from settings import EXAMPLE, config, duration, home, parse_json

PROPOSAL_TTL = timedelta(minutes=10)
CONFIRM_TTL = timedelta(minutes=2)
PR = re.compile(r"https://github\.com/([A-Za-z0-9-]+)/([\w.-]+)/pull/([1-9]\d*)/?", re.ASCII)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pr_id(url):
    match = PR.fullmatch(url) if isinstance(url, str) else None
    return [x.lower() for x in match.groups()] if match else None


def skip(reason):
    return {"action": "skip", "reason": reason}


def eligible(s, *, protect_pinned=True):
    pinned = s.get("pinned")
    return (s.get("status") == "idle" and type(pinned) is bool and not (pinned and protect_pinned)
            and s.get("archived") is False and s.get("manual") is not True)


def enroll(s):
    if not eligible(s) or s.get("manual") is not False:
        raise ValueError("Enroll only a confirmed non-manual, idle and unpinned chat")
    if not clean(s.get("currentTitle")) or s["currentTitle"] != s.get("expectedTitle"):
        raise ValueError("Confirm the current automatic title before enrolling")
    anchor = s.get("anchor", "")
    if anchor != "" and (not naming.safe_label(anchor) or len(anchor) > 48):
        raise ValueError("Invalid project anchor")
    bound = s.get("boundPR")
    if bound is not None and not pr_id(bound):
        raise ValueError("Expected a canonical GitHub pull request URL")
    return {"titleHash": digest(s["currentTitle"]), "anchor": clean(anchor), "pr": pr_id(bound)}


def archive_blocker(s, record, opts, now):
    if type(s.get("unread")) is not bool:
        return "unread status unknown"
    if s["unread"] and opts["protect_unread"]:
        return "unread chat protected"
    if s.get("scheduled") is not False:
        return "scheduled or schedule status unknown"
    policy = opts["dependency_policy"]
    if policy != "off":
        for key in ("worktreeSafe", "childrenSafe"):
            evidence = s.get(key)
            if evidence is None and policy == "balanced":
                continue
            if evidence is not True:
                return "worktree or dependents need review"
    if s.get("followUp") is not False:
        return "follow-up status unclear"
    last = timestamp(s.get("lastTurnAt"))
    if not last or last > now:
        return "missing or future conversation time"
    pr = s.get("pullRequest")
    if record["pr"] is None:
        if s.get("prState") != "none" or pr is not None or s.get("boundPR") is not None:
            return "PR state unknown or not bound"
        since, delay = last, duration(opts["inactive"])
    else:
        if not isinstance(pr, dict) or pr_id(pr.get("url")) != record["pr"]:
            return "missing or different PR"
        since = timestamp(pr.get("mergedAt"))
        if s.get("prState") != "merged" or pr.get("merged") is not True or not since:
            return "open, closed without merge or unverified PR"
        if last > since:
            return "work continued after the merge"
        delay = duration(opts["merged"])
    if delay is None:
        return "preserve by configuration"
    if now - since < delay:
        return "waiting for archive timer"
    return None


def naming_blocker(s, record, opts, now):
    if opts["mode"] == "original":
        return "keep original title"
    count = s.get("turnCount")
    if type(count) is not int or count < 1:
        return "need the completed turn count"
    if "lastCount" in record:
        if opts["mode"] == "first":
            return "first prompt already evaluated"
        if count - record["lastCount"] < opts["min_new_turns"]:
            return "waiting for more conversation"
        if now - timestamp(record["lastCheck"]) < timedelta(hours=opts["cooldown_hours"]):
            return "rename cooldown"
    return None


def suggest(s, opts, anchor, allow_deepseek, preview=False):
    if opts["mode"] == "original":
        return skip("keep original title")
    if opts["engine"] == "supplied":
        answer = s
        if type(answer.get("improve")) is not bool:
            raise ValueError("Supply an explicit improve decision")
    else:
        payload = naming.context(s, opts, anchor)
        if not allow_deepseek:
            if preview:
                return {"action": "preview", "reason": "Offline payload inspection", "redaction": opts["redaction"],
                        "outbound": json.loads(payload)}
            return skip("DeepSeek disabled")
        answer = naming.request(payload, opts)
    titles, keyword = naming.format_titles(answer, s, opts, anchor)
    selected = titles[opts["mode"]]
    if preview:
        return {"action": "preview", "titles": titles, "selected": selected,
                "improve": answer["improve"]}
    if opts["protect_recognizable"] and answer.get("improve") is not True:
        return skip("keep recognizable title")
    if selected.casefold() == clean(s["currentTitle"]).casefold():
        return skip("unchanged title")
    if opts["mode"] == "hybrid" and len(selected) <= len(keyword):
        return skip("anchor leaves no room for a task")
    return {"action": "rename", "title": selected}


def confirming(pending, now):
    return bool(pending and "checked" in pending and
                timedelta(0) <= now - timestamp(pending["checked"]) <= CONFIRM_TTL)


def matches_proposal(s, pending):
    return bool(pending and pending.get("proposalId") and s.get("proposalId") == pending["proposalId"])


def naming_inputs(snapshot, record):
    # Use exactly the same binding in offline inspection and generation.
    data = dict(snapshot)
    if record is not None:
        data["anchor"] = record["anchor"]
        data.pop("pr", None)
        binding = record["pr"]
    else:
        binding = pr_id(snapshot.get("boundPR"))
    if binding:
        data["pr"] = int(binding[2])
    return data


def title_fingerprint(s, scan_host):
    """A desktop history row may display the thread ID in place of a title."""
    title = s.get("currentTitle")
    if title is not None and not isinstance(title, str):
        raise ValueError("Invalid title metadata")
    if not clean(title) or (scan_host and clean(title) == s["threadId"]):
        return None
    return digest(title)


def decide(s, record, cfg, now, allow_deepseek=False, recheck=False, scan_host=None, *, preview=False):
    """Enrolled and archive-only targets share the same guards and check lifecycle."""
    if record is None:
        return skip("not enrolled")
    if record.get("locked"):
        return skip("manual change detected, management paused")
    pending = record.get("pending")
    # A matching check consumes the proposal. Restore it only on success, so a
    # failed safety check cannot be replayed or block a fresh plan.
    if recheck and matches_proposal(s, pending) and "checked" not in pending:
        record.pop("pending")
    observed = title_fingerprint(s, scan_host)
    if observed is None and (not scan_host or record["titleHash"] is not None):
        return skip("missing title")
    if (confirming(pending, now) and pending["action"] == "rename" and pending["title"] == s["currentTitle"]
            and s.get("manual") is not True):
        # Another run may see the desktop write before its owner confirms it.
        return skip("rename awaiting confirmation")
    if observed != record["titleHash"] or s.get("manual") is True:
        record.pop("pending", None)
        record["locked"] = True
        return skip("manual change detected, management paused")
    operation = s.get("operation")
    protect_pinned = operation != "archive" or cfg["archive"]["protect_pinned"]
    if not eligible(s, protect_pinned=protect_pinned):
        if s.get("pinned") is True and protect_pinned:
            return skip("pinned chat protected")
        return skip("chat must be idle and unarchived with known pin status")
    if operation not in ("rename", "archive"):
        raise ValueError("Specify operation rename or archive")
    if pending and now - timestamp(pending["created"]) > PROPOSAL_TTL and not confirming(pending, now):
        record.pop("pending", None)
        pending = None
    if recheck:
        if (not matches_proposal(s, pending) or pending["action"] != operation
                or "checked" in pending or pending.get("scanHost") != scan_host):
            return skip("no matching unexpired proposal")
    elif pending:
        return skip("proposal awaiting verification")
    last = timestamp(s.get("lastTurnAt"))
    if not last or last > now:
        return skip("missing or future conversation time")
    if recheck and (s["lastTurnAt"] != pending["lastTurnAt"] or
                    s["pinned"] != pending.get("pinned") or
                    pending["policy"] != digest(json.dumps(cfg, sort_keys=True)) or
                    s.get("turnCount") != pending["turnCount"]):
        return skip("conversation or config changed")
    if operation == "archive":
        if scan_host and (s.get("boundPR") is not None or record["pr"]) and (
                not record["pr"] or pr_id(s.get("boundPR")) != record["pr"]):
            return skip("missing or different PR binding")
        reason = archive_blocker(s, record, cfg["archive"], now)
    else:
        reason = naming_blocker(s, record, cfg["naming"], now)
    if reason:
        return skip(reason)
    if preview:
        # An observation cannot be submitted to the desktop as a proposal.
        return {"action": "preview", "eligible": True}
    merged_at = None
    if operation == "archive" and record["pr"]:
        merged_at = timestamp(s["pullRequest"]["mergedAt"]).isoformat()
    if recheck:
        if merged_at != pending.get("mergedAt"):
            return skip("merge time changed")
        pending["checked"] = now.isoformat()
        record["pending"] = pending
        return {"action": operation, "threadId": s["threadId"], "proposalId": pending["proposalId"],
                **({"title": pending["title"]} if operation == "rename" else {})}
    proposal = {"action": "archive"}
    if operation == "rename":
        inputs = naming_inputs(s, record)
        proposal = suggest(inputs, cfg["naming"], record["anchor"], allow_deepseek)
        if proposal["action"] == "skip":
            if proposal["reason"] in ("unchanged title", "keep recognizable title"):
                record.update(lastCount=s["turnCount"], lastCheck=now.isoformat())
            return proposal
    proposal["proposalId"] = secrets.token_hex(16)
    record["pending"] = dict(proposal, created=now.isoformat(), pinned=s["pinned"],
                             lastTurnAt=s["lastTurnAt"], mergedAt=merged_at,
                             turnCount=s.get("turnCount"), policy=digest(json.dumps(cfg, sort_keys=True)))
    if scan_host:
        record["pending"]["scanHost"] = scan_host
    return dict(proposal, threadId=s["threadId"])


def confirm(s, record, now, scan_host=None):
    pending = (record or {}).get("pending")
    if (not matches_proposal(s, pending) or not confirming(pending, now)
            or pending.get("scanHost") != scan_host):
        raise ValueError("Missing or stale final check")
    observed = title_fingerprint(s, scan_host)
    if observed is None and (not scan_host or record["titleHash"] is not None):
        raise ValueError("Missing title during verification")
    expected_rename = pending["action"] == "rename" and s.get("currentTitle") == pending["title"]
    changed = observed != record["titleHash"] and not expected_rename
    if changed or s.get("manual") is True:
        record.pop("pending")
        record["locked"] = True
        return skip("manual change detected, management paused")
    if pending["action"] == "rename":
        if s.get("currentTitle") != pending["title"] or s.get("archived") is not False:
            raise ValueError("Rename not verified")
        record.update(titleHash=digest(pending["title"]), lastCount=pending["turnCount"],
                      lastCheck=now.isoformat())
    else:
        if s.get("archived") is not True:
            raise ValueError("Archive not verified")
        record["locked"] = True
    record.pop("pending")
    return {"action": "confirmed"}


def take_lock(stream):
    """Hold an OS lock until close, including when a worker terminates abruptly."""
    try:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            return False
        raise
    return True


def store_record(file, record):
    temp = tempfile.NamedTemporaryFile(mode="w", dir=file.parent, delete=False, encoding="utf-8")
    try:
        with temp:
            json.dump(record, temp)
        os.replace(temp.name, file)
    except BaseException:
        Path(temp.name).unlink(missing_ok=True)
        raise


def execute(command, s, cfg, now, allow=False, *, scan=False):
    tid = s.get("threadId")
    scan_host = None
    preview_scan = scan and command == "preview"
    if scan:
        if allow or command not in ("preview", "plan", "check", "confirm") or s.get("operation") != "archive":
            raise ValueError("Scans only support archive preview, plan, check and confirm")
        scan_host = s.get("hostId")
        if not clean(scan_host) or scan_host != clean(scan_host) or scan_host != s.get("boundHostId"):
            return skip("unconfirmed host")
    if not scan and command == "preview" and "boundThreadId" not in s:
        return suggest(naming_inputs(s, None), cfg["naming"], clean(s.get("anchor")), allow, preview=True)
    if not clean(tid) or tid != clean(tid) or tid != s.get("boundThreadId"):
        return skip("unconfirmed chat")
    folder = home() / "managed"
    file = folder / (digest(tid) + ".json")
    if command == "preview" and not scan:
        record = parse_json(file.read_text(encoding="utf-8")) if file.exists() else None
        inputs = naming_inputs(s, record)
        return suggest(inputs, cfg["naming"], clean(inputs.get("anchor")), allow, preview=True)
    # Preview reads atomically replaced files without creating a directory or lock.
    # Results are advisory. A later cleanup must plan and check again under lock.
    if not preview_scan:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Serialize updates to one chat, including the optional API call.
    # Never unlink the lock file. All processes must open the same inode.
    lock_context = nullcontext() if preview_scan else file.with_suffix(".lock").open("a+b")
    with lock_context as lock:
        if not preview_scan and not take_lock(lock):
            return skip("record locked")
        record = parse_json(file.read_text(encoding="utf-8")) if file.exists() else None
        if scan and file.exists() and (not isinstance(record, dict) or not record.get("titleHash")):
            return skip("cannot verify enrolled title")
        # A scan never enrolls a chat. Share its lock with normal watches so that
        # enrollment cannot race a checked archive. Expire abandoned proposals lazily.
        transient = file.with_suffix(".scan")
        if transient.exists():
            staged = parse_json(transient.read_text(encoding="utf-8"))
            pending = staged["pending"]
            if now - timestamp(pending["created"]) > PROPOSAL_TTL and not confirming(pending, now):
                if not preview_scan:
                    transient.unlink()
            elif not scan or record is not None or pending["scanHost"] != scan_host:
                return skip("archive scan in progress")
            else:
                record = staged
                file = transient
        if scan and record is None:
            if command not in ("preview", "plan"):
                return skip("no matching unexpired proposal")
            file = transient
            # A null hash is valid only in a transient, host-bound archive scan.
            record = {"titleHash": title_fingerprint(s, scan_host), "pr": pr_id(s.get("boundPR"))}
        if preview_scan:
            return decide(s, record, cfg, now, scan_host=scan_host, preview=True)
        before = json.dumps(record)
        if command == "forget":
            file.unlink(missing_ok=True)
            return {"action": "forgotten"}
        if command == "enroll":
            if record is not None:
                return skip("already enrolled")
            record = enroll(s)
            result = {"action": "enrolled"}
        elif command == "confirm":
            result = confirm(s, record, now, scan_host)
        elif command in ("plan", "check"):
            result = decide(s, record, cfg, now, allow, command == "check", scan_host)
        else:
            raise ValueError("Unknown command")
        if file == transient and not record.get("pending"):
            transient.unlink(missing_ok=True)
        elif json.dumps(record) != before:
            store_record(file, record)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="preview",
                        choices=["init", "status", "preview", "enroll", "plan", "check", "confirm", "forget"])
    parser.add_argument("--allow-deepseek", action="store_true", help="permit one request using the configured redaction")
    parser.add_argument("--demo", action="store_true", help="format the bundled offline example")
    parser.add_argument("--scan", action="store_true", help="archive only, without enrollment. Use preview --scan for a read-only assessment")
    args = parser.parse_args()
    if args.scan and (args.command not in ("preview", "plan", "check", "confirm") or args.allow_deepseek or args.demo):
        parser.error("--scan is only for offline archive preview, plan, check and confirm")
    if args.demo:
        if args.command != "preview" or args.allow_deepseek:
            parser.error("--demo works only for offline previews")
        cfg = config({"naming": {"engine": "supplied"}})
        s = parse_json(EXAMPLE.with_name("example.json").read_text(encoding="utf-8"))
        s.pop("boundThreadId", None)  # The demo never consults enrollment state.
    elif args.command == "status":
        cfg = config()
        opts = cfg["naming"]
        print(json.dumps({"engine": opts["engine"], "redaction": opts["redaction"],
                          "keyAvailable": bool(naming.api_key()), "archive": cfg["archive"]}))
        return
    elif args.command == "init":
        home().mkdir(mode=0o700, parents=True, exist_ok=True)
        with (home() / "config.json").open("x", encoding="utf-8") as stream:
            stream.write(EXAMPLE.read_text(encoding="utf-8"))
        print(json.dumps({"config": str(home() / "config.json")}))
        return
    else:
        cfg = config()
        s = parse_json(sys.stdin.buffer.read())
    if not isinstance(s, dict):
        raise ValueError("Expected one JSON object")
    print(json.dumps(execute(args.command, s, cfg, datetime.now(timezone.utc),
                             args.allow_deepseek, scan=args.scan)))


if __name__ == "__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("Existing file preserved. Edit your current configuration.")
    except (OSError, http.client.HTTPException):
        sys.exit("Cannot access the local store or DeepSeek. No chat change authorized.")
    except (ValueError, TypeError) as err:
        sys.exit(f"Housekeeper: {err}")
