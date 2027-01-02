"""Offline tests. Only synthetic chats and a temporary state directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "plugins/housekeeper/skills/tidy-chats"
sys.path.insert(0, str(SKILL / "scripts"))

import naming
import plan
import settings


class HousekeeperTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOUSEKEEPER_HOME=tmp.name, DEEPSEEK_API_KEY="")
        env.start()
        self.addCleanup(env.stop)
        self.now = datetime(2026, 2, 1, tzinfo=timezone.utc)
        self.s = json.loads((SKILL / "example.json").read_text(encoding="utf-8"))
        self.cfg = settings.config({"naming": {"engine": "supplied"}})

    def call(self, command, **changes):
        result = plan.execute(command, {**self.s, **changes}, self.cfg, self.now)
        if command == "plan" and "proposalId" in result:
            self.s["proposalId"] = result["proposalId"]
        return result

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SKILL / "scripts/plan.py"), *args],
                              input=json.dumps(self.s).encode(), capture_output=True)

    def test_default_install_and_demo(self):
        demo = json.loads(self.cli("--demo").stdout)
        self.assertEqual(demo["selected"], "Parser — Handle escaped quotes")
        self.assertFalse(list(self.home.iterdir()))
        self.assertEqual(self.cli("init").returncode, 0)
        self.assertEqual(settings.config()["naming"]["engine"], "deepseek")
        self.assertIn("outbound", json.loads(self.cli("preview").stdout))
        path = self.home / "config.json"
        path.write_text('{"naming":{"mode":"original"}}', encoding="utf-8")
        self.assertNotEqual(self.cli("init").returncode, 0)
        self.assertEqual(json.loads(self.cli("preview").stdout)["action"], "skip")

    def test_blank_icon_only_rejected_when_required(self):
        for icon in ("", "   "):
            opts = dict(icon=icon, mode="template", template="{icon} {topic}")
            with self.assertRaisesRegex(ValueError, "nonblank icon"):
                settings.config({"naming": opts})
            settings.config({"naming": dict(opts, mode="keywords")})
            settings.config({"naming": dict(opts, template="{topic}")})

    def test_config_rejects_unsafe_or_unknown_settings(self):
        for cfg in ({"archive": {"inactive": "0d"}}, {"naming": {"template": "{topic.__class__}"}},
                    {"naming": {"recent_turns": True}}, {"naming": {"max_title_chars": 0}},
                    {"naming": {"api_key": "here"}}, {"manual": False}):
            with self.subTest(cfg=cfg), self.assertRaises(ValueError):
                settings.config(cfg)

    def test_failed_write_cleans_temp_and_preserves_enrollment(self):
        self.call("enroll")
        folder = self.home / "managed"
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        for target in ("plan.os.replace", "plan.json.dump"):
            with patch(target, side_effect=PermissionError("in use")):
                with self.assertRaises(PermissionError):
                    self.call("plan")
            self.assertEqual(before, {p.name: p.read_bytes() for p in folder.iterdir()})
        self.assertEqual(self.call("plan")["action"], "rename")

    def test_lock_excludes_another_process_and_recovers_after_exit(self):
        self.call("enroll")
        path = next((self.home / "managed").glob("*.lock"))
        with path.open("a+b") as holder:
            self.assertTrue(plan.take_lock(holder))
            self.assertEqual(json.loads(self.cli("forget").stdout)["reason"], "record locked")
        worker = """import os, sys, plan
handle = open(sys.argv[1], "a+b")
os._exit(0 if plan.take_lock(handle) else 1)
"""
        subprocess.run([sys.executable, "-B", "-c", worker, str(path)],
                       cwd=SKILL / "scripts", check=True, timeout=10)
        self.assertEqual(self.call("plan")["action"], "rename")

    def test_enrollment_only_for_confirmed_automatic_title(self):
        self.assertEqual(self.call("plan")["action"], "skip")
        self.assertEqual(self.call("enroll", threadId="other")["action"], "skip")
        for changes in (dict(manual=True), dict(manual=None), dict(expectedTitle="different"),
                        dict(pinned=True), dict(status="running"), dict(archived=True),
                        dict(boundPR="http://github.com/example/parser/pull/42")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.call("enroll", **changes)
        self.assertEqual(self.call("enroll")["action"], "enrolled")
        self.assertEqual(self.call("enroll")["action"], "skip")

    def test_manual_edit_even_if_reverted(self):
        self.call("enroll")
        self.call("plan")
        self.assertEqual(self.call("check", currentTitle="Pinned by me")["action"], "skip")
        self.assertIn("paused", self.call("plan")["reason"])
        self.assertEqual(self.call("plan", operation="archive")["action"], "skip")
        self.assertEqual(self.call("forget")["action"], "forgotten")
        self.assertEqual(self.call("plan")["reason"], "not enrolled")

    def test_manual_edit_during_verification_pauses_management(self):
        self.call("enroll")
        self.call("plan")
        self.call("check")
        self.assertEqual(self.call("confirm", currentTitle="My chosen title")["action"], "skip")
        self.assertIn("paused", self.call("plan")["reason"])

    def test_cli_state_persists_across_processes(self):
        (self.home / "config.json").write_text('{"naming":{"engine":"supplied"}}', encoding="utf-8")
        self.s.update(anchor="语音", topic="初始设置", keywords=["语音", "设置"])
        self.assertEqual(json.loads(self.cli("enroll").stdout)["action"], "enrolled")
        proposal = json.loads(self.cli("plan").stdout)
        self.s["proposalId"] = proposal["proposalId"]
        self.assertEqual(proposal["title"], "语音 — 初始设置")
        self.assertEqual(json.loads(self.cli("check").stdout), proposal)
        self.s["currentTitle"] = proposal["title"]
        self.assertEqual(json.loads(self.cli("confirm").stdout)["action"], "confirmed")
        self.assertEqual(json.loads(self.cli("plan").stdout)["action"], "skip")

    def test_rename_cycle_and_rate_limits(self):
        self.call("enroll", anchor="Reader")
        proposal = self.call("plan")
        self.assertEqual(proposal["title"], "Reader — Handle escaped quotes")
        self.assertEqual(self.call("plan")["action"], "skip")
        with self.assertRaises(ValueError):
            self.call("confirm", currentTitle=proposal["title"])
        self.assertEqual(self.call("check"), proposal)
        self.assertEqual(self.call("check")["action"], "skip")
        with self.assertRaises(ValueError):
            self.call("confirm")
        self.s["currentTitle"] = proposal["title"]
        self.assertEqual(self.call("confirm")["action"], "confirmed")
        self.assertIn("more conversation", self.call("plan")["reason"])
        self.s.update(turnCount=5, topic="Add streaming")
        self.assertIn("cooldown", self.call("plan")["reason"])
        self.now += timedelta(hours=24)
        self.assertEqual(self.call("plan")["title"], "Reader — Add streaming")
        state = next((self.home / "managed").glob("*.json")).read_text()
        for field in ("firstPrompt", "currentTitle", "threadId"):
            self.assertNotIn(self.s[field], state)

    def test_title_decision_and_original(self):
        self.call("enroll")
        self.assertIn("recognizable", self.call("plan", improve=False)["reason"])
        self.assertEqual(self.call("plan")["action"], "skip")
        self.cfg["naming"].update(mode="original", protect_recognizable=False)
        self.assertIn("original", self.call("plan", turnCount=12)["reason"])
        self.cfg["naming"]["mode"] = "latest"
        self.now += timedelta(days=1)
        self.assertEqual(self.call("plan", turnCount=12, improve=False)["title"], self.s["topic"])
        self.assertEqual(self.call("check", manual=True)["action"], "skip")

    def test_confirmation_window_outlives_proposal_deadline(self):
        self.call("enroll")
        proposal = self.call("plan")
        self.now += timedelta(seconds=580)
        self.assertEqual(self.call("check"), proposal)
        self.now += timedelta(seconds=21)
        self.assertEqual(self.call("plan", operation="archive")["action"], "skip")
        self.s["currentTitle"] = proposal["title"]
        self.assertEqual(self.call("plan")["action"], "skip")
        self.assertEqual(self.call("confirm")["action"], "confirmed")

    def test_stale_runner_cannot_use_newer_proposal(self):
        self.call("enroll")
        first = self.call("plan")
        self.now += timedelta(minutes=11)
        second = self.call("plan")
        self.assertNotEqual(first["proposalId"], second["proposalId"])
        for old in (None, first["proposalId"]):
            self.assertEqual(self.call("check", proposalId=old)["action"], "skip")
        self.assertEqual(self.call("check"), second)
        self.s["currentTitle"] = second["title"]
        with self.assertRaises(ValueError):
            self.call("confirm", proposalId=first["proposalId"])
        self.assertEqual(self.call("confirm")["action"], "confirmed")

    def test_stale_or_changed_proposal(self):
        self.call("enroll")
        self.call("plan")
        self.now += timedelta(minutes=11)
        self.assertEqual(self.call("check")["action"], "skip")
        self.call("plan")
        self.assertEqual(self.call("check", turnCount=3)["action"], "skip")
        self.call("plan")
        self.cfg["naming"]["mode"] = "keywords"
        self.assertEqual(self.call("check")["action"], "skip")
        self.call("plan")
        title = self.call("check")["title"]
        self.now += timedelta(minutes=3)
        with self.assertRaises(ValueError):
            self.call("confirm", currentTitle=title)

    def test_dependency_policy_matrix(self):
        self.assertEqual(settings.config()["archive"]["dependency_policy"], "balanced")
        for invalid in (None, False, 0, {}, [], "default", "OFF", "balanced "):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "dependency_policy"):
                settings.config({"archive": {"dependency_policy": invalid}})
        for mode in ("balanced", "strict", "off"):
            opts = settings.config({"archive": {"dependency_policy": mode}})["archive"]
            for tree in (True, False, None):
                for children in (True, False, None):
                    with self.subTest(mode=mode, tree=tree, children=children):
                        snapshot = dict(self.s, worktreeSafe=tree, childrenSafe=children)
                        reason = plan.archive_blocker(snapshot, plan.enroll(self.s), opts, self.now)
                        allowed = (mode == "off" or (tree and children) or
                                   (mode == "balanced" and False not in (tree, children)))
                        self.assertEqual(reason is None, bool(allowed))

    def test_balanced_scan_missing_fields_drift_and_recheck(self):
        self.s.pop("worktreeSafe")
        self.s.pop("childrenSafe")
        for key in ("worktreeSafe", "childrenSafe"):
            for unsafe in (False, "unknown", 0, 1, []):
                self.assertEqual(self.scan(**{key: unsafe})["action"], "skip")
            self.assertEqual(self.scan()["action"], "archive")
            self.assertEqual(self.scan("check", **{key: False})["action"], "skip")
            self.assertEqual(self.scan("check")["action"], "skip")
        self.assertEqual(self.scan()["action"], "archive")
        self.cfg["archive"]["dependency_policy"] = "off"
        self.assertEqual(self.scan("check")["reason"], "conversation or config changed")
        self.cfg["archive"]["dependency_policy"] = "strict"
        self.assertEqual(self.scan()["action"], "skip")
        self.cfg["archive"]["dependency_policy"] = "balanced"
        proposal = self.scan()
        self.assertEqual(self.scan("check"), proposal)
        self.assertEqual(self.scan("confirm", archived=True)["action"], "confirmed")

    def test_off_only_relaxes_dependency_checks(self):
        self.cfg["archive"]["dependency_policy"] = "off"
        self.s.update(worktreeSafe=False, childrenSafe=False)
        for changes in (dict(pinned=True), dict(status="notLoaded"), dict(manual=True),
                        dict(unread=True), dict(scheduled=None), dict(scheduled=True),
                        dict(followUp=None), dict(followUp=True), dict(prState="unknown"),
                        dict(lastTurnAt=self.now.isoformat()), dict(boundHostId="other")):
            with self.subTest(changes=changes):
                self.assertEqual(self.scan(**changes)["action"], "skip")
        self.s.update(boundPR=None, pullRequest=None, prState="none")
        self.assertEqual(self.scan(lastTurnAt=self.now.isoformat())["action"], "skip")
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.scan("check", scheduled=True)["action"], "skip")

    def test_archive_guards_and_recheck(self):
        self.cfg["archive"]["dependency_policy"] = "strict"
        self.call("enroll")
        self.s["operation"] = "archive"
        for field in ("unread", "scheduled", "worktreeSafe", "childrenSafe", "followUp",
                      "status", "lastTurnAt", "prState", "pullRequest", "archived", "pinned"):
            with self.subTest(field=field):
                self.assertEqual(self.call("plan", **{field: None})["action"], "skip")
        for changes in (dict(prState="open"), dict(lastTurnAt="2026-01-10T16:00:00Z"),
                        dict(pullRequest=dict(self.s["pullRequest"], merged=False)),
                        dict(pullRequest=dict(self.s["pullRequest"], url=self.s["boundPR"]+"2")),
                        dict(unread=True), dict(scheduled=True), dict(followUp=True)):
            with self.subTest(changes=changes):
                self.assertEqual(self.call("plan", **changes)["action"], "skip")
        self.cfg["archive"]["merged"] = "preserve"
        self.assertEqual(self.call("plan")["action"], "skip")
        self.cfg["archive"]["merged"] = "24h"
        self.now = naming.timestamp(self.s["pullRequest"]["mergedAt"]) + timedelta(hours=23)
        self.assertEqual(self.call("plan")["action"], "skip")
        self.now += timedelta(hours=1)
        self.assertEqual(self.call("plan")["action"], "archive")
        self.assertEqual(self.call("check", pinned=True)["action"], "skip")
        self.assertEqual(self.call("check")["action"], "skip")
        self.assertEqual(self.call("plan")["action"], "archive")
        self.assertEqual(self.call("check")["action"], "archive")
        for title in (None, "", "   "):
            with self.assertRaises(ValueError):
                self.call("confirm", archived=True, currentTitle=title)
        with self.assertRaises(ValueError):
            self.call("confirm")
        self.assertEqual(self.call("confirm", archived=True)["action"], "confirmed")

    def test_recheck_consumes_changed_merge_and_allows_replan(self):
        self.call("enroll")
        for corrected in ("2026-01-10T11:00:00Z", "2026-01-10T14:00:00Z"):
            self.assertEqual(self.call("plan", operation="archive")["action"], "archive")
            pr = dict(self.s["pullRequest"], mergedAt=corrected)
            self.assertEqual(self.call("check", operation="archive", pullRequest=pr)["action"], "skip")
        self.assertEqual(self.call("plan")["action"], "rename")

    def test_inactive_requires_no_pr(self):
        self.s.update(boundPR=None, operation="archive")
        self.call("enroll")
        self.assertEqual(self.call("plan")["action"], "skip")
        self.s.update(prState="none", pullRequest=None)
        self.now = naming.timestamp(self.s["lastTurnAt"]) + timedelta(days=6)
        self.assertEqual(self.call("plan")["action"], "skip")
        self.now += timedelta(days=1)
        self.assertEqual(self.call("plan")["action"], "archive")

    def scan(self, command="plan", **changes):
        snapshot = dict(self.s, hostId="local", boundHostId="local", operation="archive")
        snapshot.pop("expectedTitle", None)
        snapshot.pop("manual", None)
        snapshot.update(changes)
        result = plan.execute(command, snapshot, self.cfg, self.now, scan=True)
        if command == "plan" and "proposalId" in result:
            self.s["proposalId"] = result["proposalId"]
        return result

    def test_unread_protection_is_opt_out_and_strictly_boolean(self):
        self.assertTrue(settings.config()["archive"]["protect_unread"])
        self.assertEqual(self.scan(unread=True)["reason"], "unread chat protected")
        for value in (0, 1, "false", None, []):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "protect_unread"):
                settings.config({"archive": {"protect_unread": value}})
        (self.home / "config.json").write_text('{"archive":{"protect_unread":false}}', encoding="utf-8")
        self.cfg = settings.config()
        self.assertFalse(json.loads(self.cli("status").stdout)["archive"]["protect_unread"])
        for changes in (dict(unread=None), dict(unread=0), dict(pinned=True), dict(scheduled=True),
                        dict(scheduled=None), dict(status="notLoaded"), dict(followUp=True),
                        dict(worktreeSafe=False), dict(childrenSafe=False), dict(prState="open"),
                        dict(lastTurnAt=self.now.isoformat())):
            with self.subTest(changes=changes):
                self.assertEqual(self.scan(**{"unread": True, **changes})["action"], "skip")
        proposal = self.scan(unread=True)
        self.assertEqual(proposal["action"], "archive")
        self.assertEqual(self.scan("check", unread=True), proposal)

    def test_unread_opt_out_respects_inactivity_timer_and_policy_changes(self):
        self.cfg["archive"]["protect_unread"] = False
        self.s.update(operation="archive", unread=True, boundPR=None, prState="none", pullRequest=None)
        self.call("enroll")
        self.now = naming.timestamp(self.s["lastTurnAt"]) + timedelta(days=6)
        self.assertEqual(self.call("plan")["action"], "skip")
        self.now += timedelta(days=1)
        self.assertEqual(self.call("plan")["action"], "archive")
        self.cfg["archive"]["protect_unread"] = True
        self.assertEqual(self.call("check")["action"], "skip")
        self.assertEqual(self.call("plan")["action"], "skip")

    def test_pinned_protection_independent_of_unread_and_rechecked(self):
        self.cfg = settings.config({"archive": {"protect_unread": False}})
        self.assertTrue(self.cfg["archive"]["protect_pinned"])
        for unread in (True, False):
            self.assertEqual(self.scan(pinned=True, unread=unread)["reason"], "pinned chat protected")
            self.assertEqual(self.scan(unread=unread)["action"], "archive")
            self.assertEqual(self.scan("check", pinned=True, unread=unread)["action"], "skip")
            self.assertEqual(self.scan("check", unread=unread)["action"], "skip")
        for value in (0, 1, "false", None, []):
            with self.assertRaisesRegex(ValueError, "protect_pinned"):
                settings.config({"archive": {"protect_pinned": value}})

    def test_pin_setting_only_applies_to_archiving_with_stable_pin_state(self):
        self.cfg["archive"]["protect_pinned"] = False
        for pinned in (None, 0, 1, "false"):
            self.assertEqual(self.scan(pinned=pinned)["action"], "skip")
        self.assertEqual(self.scan(pinned=True, unread=True)["action"], "skip")
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.scan("check", pinned=True)["action"], "skip")
        with self.assertRaises(ValueError):
            self.call("enroll", pinned=True)
        self.call("enroll")
        self.assertEqual(self.call("plan", pinned=True)["action"], "skip")
        proposal = self.scan(pinned=True)
        self.assertEqual(proposal["action"], "archive")
        self.assertEqual(self.scan("check", pinned=True), proposal)

    def test_archive_preview_cli_has_no_authority_or_side_effects(self):
        self.s.update(operation="archive", hostId="local", boundHostId="local")
        preview = self.cli("preview", "--scan")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(json.loads(preview.stdout), {"action": "preview", "eligible": True})
        self.assertNotEqual(self.cli("preview", "--scan", "--allow-deepseek").returncode, 0)
        self.assertNotEqual(self.cli("preview", "--scan", "--demo").returncode, 0)
        self.s.pop("boundThreadId")
        self.assertEqual(json.loads(self.cli("preview", "--scan").stdout), plan.skip("unconfirmed chat"))
        self.assertEqual(list(self.home.iterdir()), [])

    def test_archive_preview_and_plan_agree_on_blockers(self):
        for changes in (dict(pinned=True), dict(unread=True), dict(scheduled=True),
                        dict(worktreeSafe=False), dict(childrenSafe=False), dict(followUp=True),
                        dict(boundHostId="wrong"), dict(boundThreadId="wrong"), dict(prState="open"),
                        dict(status="busy"), dict(lastTurnAt=self.now.isoformat())):
            with self.subTest(changes=changes):
                result = self.scan("preview", **changes)
                self.assertEqual(result["action"], "skip")
                self.assertEqual(result, self.scan(**changes))

    def test_archive_preview_does_not_write_or_consume_pending_scans(self):
        preview = {"action": "preview", "eligible": True}
        with patch("plan.secrets.token_hex", side_effect=AssertionError), \
                patch("naming.request", side_effect=AssertionError):
            self.assertEqual(self.scan("preview", currentTitle=None), preview)
            self.assertEqual(self.scan("preview"), preview)
        self.assertFalse(self.home.joinpath("managed").exists())
        self.assertEqual(self.scan()["action"], "archive")
        file, = (self.home / "managed").glob("*.scan")
        before = file.read_bytes()
        self.assertEqual(self.scan("preview")["action"], "skip")
        self.assertEqual(self.scan("preview", boundHostId="other", hostId="other")["action"], "skip")
        self.now += plan.PROPOSAL_TTL + timedelta(seconds=1)
        self.assertEqual(self.scan("preview"), preview)
        self.assertEqual(file.read_bytes(), before)

    def test_archive_preview_never_writes_a_manual_lock(self):
        self.call("enroll")
        file, = (self.home / "managed").glob("*.json")
        before = file.read_bytes()
        self.assertEqual(self.scan("preview", currentTitle="Changed")["action"], "skip")
        self.assertEqual(self.scan("preview"), {"action": "preview", "eligible": True})
        self.assertEqual(file.read_bytes(), before)
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.scan("preview")["action"], "skip")
        self.assertEqual(self.scan("check")["action"], "archive")

    def test_scan_lifecycle_without_enrollment(self):
        self.s.update(boundPR=None, prState="none", pullRequest=None)
        self.now = naming.timestamp(self.s["lastTurnAt"]) + timedelta(days=7)
        self.assertEqual(self.scan(lastTurnAt=(self.now - timedelta(days=6)).isoformat())["action"], "skip")
        proposal = self.scan()
        self.assertEqual(proposal["action"], "archive")
        folder = self.home / "managed"
        self.assertFalse(list(folder.glob("*.json")))
        self.assertEqual(self.call("enroll")["action"], "skip")
        self.assertEqual(self.call("check", operation="archive")["action"], "skip")
        self.assertEqual(self.scan("check", hostId="other", boundHostId="other")["action"], "skip")
        self.assertEqual(self.scan("check"), proposal)
        self.assertEqual(self.scan("check")["action"], "skip")
        with self.assertRaises(ValueError):
            self.scan("confirm")
        self.assertEqual(self.scan("confirm", archived=True)["action"], "confirmed")
        self.assertFalse(list(folder.glob("*.scan")))
        self.assertEqual(self.call("plan")["reason"], "not enrolled")

    def test_scan_is_archive_only(self):
        for args in [("init",), ("enroll",), ("preview",), ("forget",), ("plan",),
                     ("plan", "--allow-deepseek"), ("--demo",)]:
            with self.subTest(args=args):
                self.assertNotEqual(self.cli(*args, "--scan").returncode, 0)
        self.s.update(operation="archive", hostId="local", boundHostId="local")
        proposal = json.loads(self.cli("plan", "--scan").stdout)
        self.assertEqual(proposal["action"], "archive")
        self.s.update(proposalId=proposal["proposalId"])
        self.assertEqual(json.loads(self.cli("check", "--scan").stdout), proposal)
        self.s["archived"] = True
        self.assertEqual(json.loads(self.cli("confirm", "--scan").stdout)["action"], "confirmed")

    def test_untitled_scan_verifies_archive_without_enrollment(self):
        self.s.pop("currentTitle")
        self.s.update(boundPR=None, pullRequest=None, prState="none")
        for title in (None, "", "  ", self.s["threadId"]):
            with self.subTest(title=title):
                proposal = self.scan(currentTitle=title)
                self.assertEqual(proposal["action"], "archive")
                self.assertEqual(self.scan("check"), proposal)
                self.assertEqual(self.scan("check")["action"], "skip")
                with self.assertRaisesRegex(ValueError, "Archive not verified"):
                    self.scan("confirm", archived=False)
                self.assertEqual(self.scan("confirm", archived=True, currentTitle=title)["action"], "confirmed")
        folder = self.home / "managed"
        self.assertFalse(list(folder.glob("*.scan")))
        self.assertFalse(list(folder.glob("*.json")))

    def test_untitled_scan_preserves_guards(self):
        self.s["currentTitle"] = None
        for changes in (dict(manual=True), dict(unread=True), dict(pinned=True), dict(scheduled=True),
                        dict(worktreeSafe=False), dict(childrenSafe=False), dict(followUp=None),
                        dict(status="notLoaded"), dict(archived=True), dict(prState="open"),
                        dict(boundThreadId="wrong"), dict(boundHostId="wrong"),
                        dict(lastTurnAt=self.now.isoformat())):
            with self.subTest(changes=changes):
                self.assertEqual(self.scan(**changes)["action"], "skip")
        with self.assertRaises(ValueError):
            self.scan(currentTitle=123)
        with self.assertRaises(ValueError):
            self.scan(operation="rename")
        for changes in (dict(currentTitle="A new title"), dict(manual=True), dict(pinned=True)):
            self.assertEqual(self.scan()["action"], "archive")
            self.assertEqual(self.scan("check", **changes)["action"], "skip")
            self.assertEqual(self.scan("check")["action"], "skip")
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.scan("check", hostId="other", boundHostId="other")["action"], "skip")
        self.assertEqual(self.scan("check")["action"], "archive")
        self.assertEqual(self.scan("confirm", archived=True, currentTitle="edited")["action"], "skip")

    def test_archive_scan_still_protects_known_titles(self):
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.scan("check", currentTitle=None)["action"], "skip")
        self.call("enroll")
        for title in (None, "", self.s["threadId"]):
            self.assertEqual(self.scan(currentTitle=title)["action"], "skip")
        for title in (None, ""):
            self.assertEqual(self.call("plan", currentTitle=title)["action"], "skip")
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.scan("check")["action"], "archive")
        with self.assertRaisesRegex(ValueError, "Missing title"):
            self.scan("confirm", currentTitle=None, archived=True)

    def test_scan_guards_and_expiry(self):
        self.cfg["archive"]["dependency_policy"] = "strict"
        for field in ("status", "hostId", "boundHostId", "boundThreadId",
                      "unread", "scheduled", "worktreeSafe", "childrenSafe", "followUp",
                      "lastTurnAt", "prState", "pullRequest", "boundPR", "archived", "pinned"):
            with self.subTest(field=field):
                self.assertEqual(self.scan(**{field: None})["action"], "skip")
        for changes in (dict(status="notLoaded"), dict(manual=True), dict(unread=True),
                        dict(boundPR="oops", prState="none", pullRequest=None), dict(followUp=True),
                        dict(lastTurnAt="2026-01-11T12:00:00Z"), dict(prState="open")):
            self.assertEqual(self.scan(**changes)["action"], "skip")
        self.assertFalse(list((self.home / "managed").glob("*.scan")))
        self.cfg["archive"]["merged"] = "preserve"
        self.assertEqual(self.scan()["action"], "skip")
        self.cfg["archive"]["merged"] = "24h"
        self.now = naming.timestamp(self.s["pullRequest"]["mergedAt"]) + timedelta(hours=23)
        self.assertEqual(self.scan()["action"], "skip")
        self.now += timedelta(hours=1)
        self.assertEqual(self.scan()["action"], "archive")
        self.now += timedelta(minutes=11)
        self.assertEqual(self.scan("check")["action"], "skip")
        self.assertEqual(self.call("enroll")["action"], "enrolled")

    def test_scan_failed_check_consumes_proposal(self):
        for changes in (dict(pinned=True), dict(scheduled=True), dict(currentTitle="edited"),
                        dict(boundPR=self.s["boundPR"]+"1"), dict(boundPR=None),
                        dict(prState="none", pullRequest=None),
                        dict(worktreeSafe=False), dict(childrenSafe=False)):
            self.assertEqual(self.scan()["action"], "archive")
            self.assertEqual(self.scan("check", **changes)["action"], "skip")
            self.assertEqual(self.scan("check")["action"], "skip")

    def test_scan_respects_existing_watch_and_manual_lock(self):
        self.call("enroll")
        self.assertEqual(self.scan(prState="none", boundPR=None, pullRequest=None)["action"], "skip")
        self.assertEqual(self.scan()["action"], "archive")
        self.assertEqual(self.call("plan")["action"], "skip")
        self.assertEqual(self.scan("check", currentTitle="manual")["action"], "skip")
        self.assertIn("paused", self.scan()["reason"])
        self.assertIn("paused", self.call("plan")["reason"])

    def test_display_modes_and_metadata(self):
        for mode, title in (("first", "Parser · CSV · Quotes"), ("latest", "Handle escaped quotes"),
                            ("keywords", "Parser · CSV · Quotes"), ("template", "csv-tools #42 · 2026-01-09 · Parser")):
            self.cfg["naming"].update(mode=mode, template="{repo} #{pr} · {date} · {anchor}")
            self.assertEqual(self.call("preview")["selected"], title)
        with self.assertRaises(ValueError):
            self.call("preview", repo=None)
        self.cfg["naming"].update(mode="hybrid", max_title_chars=16)
        self.assertEqual(len(self.call("preview")["selected"]), 16)
        for topic in ("test\nother", "a\u202eb", "https://example.org", "", "password=foo"):
            with self.assertRaises(ValueError):
                self.call("preview", topic=topic)

    @patch("naming.request")
    def test_bound_preview_matches_actual_payload(self, request):
        self.call("enroll", anchor="PrivateLabel")
        self.s.pop("anchor")
        self.s.pop("boundPR")
        self.cfg = settings.config()
        preview = self.call("preview")["outbound"]
        self.assertEqual(preview["anchor"], "PrivateLabel")
        request.return_value = self.s
        plan.execute("plan", self.s, self.cfg, self.now, True)
        self.assertEqual(preview, json.loads(request.call_args.args[0]))
        self.cfg = settings.config({"naming": {"engine": "supplied", "mode": "template",
                                               "template": "{anchor} #{pr}"}})
        self.assertEqual(self.call("preview", pr=99)["selected"], "PrivateLabel #42")
        self.assertEqual(self.call("preview", threadId="different")["action"], "skip")

    def test_scrub_preserves_the_task_after_a_path(self):
        for path in (r"C:\work\demo\voice.py", r'"C:\My Projects\voice config"',
                     r"C:\My Projects\voice.py", "'/home/demo/Voice Project'"):
            text = f"Fix {path} so it remembers the speaker."
            self.assertEqual(naming.scrub(text), "Fix [location] so it remembers the speaker.")
        self.assertEqual(naming.scrub(r"Open C:\work\build.v2 folder\private"), "Open [location]")

    def test_scrub_connection_strings(self):
        for scheme in ("postgres", "postgresql+asyncpg", "redis", "mongodb+srv", "ssh"):
            uri = f"{scheme}://app:demo_pass_123@db:5432/app"
            self.assertEqual(naming.scrub("DATABASE_URL=" + uri), "DATABASE_URL=[location]")
            self.assertFalse(naming.safe_label(uri))

    def test_minimal_default_preserves_retrieval_terms(self):
        self.cfg = settings.config()
        self.assertEqual(self.cfg["naming"]["redaction"], "minimal")
        useful = "See https://example.org/team/parser /src/parser/main.py dev@example.org " + "a" * 42
        for sample in ("password=private", "Authorization: Bearer private", "API_KEY: 'private'",
                       "https://example.org?token=private", "postgres://app:private@db:5432/db",
                       "-----BEGIN PRIVATE KEY-----\nprivate\n-----END PRIVATE KEY-----"):
            self.s["firstPrompt"] = useful + "\n" + sample
            preview = self.call("preview")
            self.assertEqual(preview["redaction"], "minimal")
            self.assertIn(useful, preview["outbound"]["firstPrompt"])
            self.assertNotIn("private", preview["outbound"]["firstPrompt"])
        self.cfg["naming"]["redaction"] = "strict"
        text = self.call("preview")["outbound"]["firstPrompt"]
        for fragment in ("example.org", "main.py", "a" * 42, "private"):
            self.assertNotIn(fragment, text)

    @patch("naming.request")
    def test_modes_apply_to_every_sent_field(self, request):
        text = "user@example.org\npassword=demo"
        self.s.update(firstPrompt=text, turns=[[text, text]], currentTitle=text)
        request.return_value = self.s
        for mode in ("minimal", "strict", "off"):
            self.cfg = settings.config({"naming": {"redaction": mode}})
            data = self.call("preview")["outbound"]
            self.assertEqual(data["firstPrompt"], data["currentTitle"])
            self.assertEqual(data["turns"], [[data["firstPrompt"]] * 2])
            self.assertEqual(data["firstPrompt"] == text, mode == "off")
            self.assertEqual("demo" in data["firstPrompt"], mode == "off")
            self.assertEqual("user@example.org" in data["firstPrompt"], mode != "strict")
            plan.execute("preview", self.s, self.cfg, self.now, True)
            self.assertEqual(data, json.loads(request.call_args.args[0]))
            self.assertEqual(set(data), {"firstPrompt", "turns", "currentTitle", "anchor", "mode"})
        self.assertEqual(request.call_count, 3)
        with self.assertRaises(ValueError):
            naming.format_titles(
                dict(self.s, topic="password=demo"), self.s, self.cfg["naming"])

    def test_invalid_redaction_is_rejected(self):
        for value in (None, "", "none", False, 0, "Strict"):
            with self.assertRaises(ValueError):
                settings.config({"naming": {"redaction": value}})

    def test_status_is_local_and_never_prints_the_key(self):
        os.environ["DEEPSEEK_API_KEY"] = "private-placeholder"
        status = self.cli("status")
        self.assertEqual(json.loads(status.stdout), dict(engine="deepseek", redaction="minimal", keyAvailable=True,
                                                        archive=settings.config()["archive"]))
        self.assertNotIn(b"private-placeholder", status.stdout + status.stderr)
        # Windows can drop empty variables when spawning a child process.
        os.environ["DEEPSEEK_API_KEY"] = " "
        self.assertFalse(json.loads(self.cli("status").stdout)["keyAvailable"])

    def test_context_minimization(self):
        self.cfg = settings.config({"naming": {"redaction": "strict"}})
        self.s["turns"] *= 5
        self.s["firstPrompt"] = 'a@example.com {"api_key": "private value"}\nBearer abcdef\nC:\\Users\\Alice\\file'
        data = self.call("preview")["outbound"]
        self.assertEqual(len(data["turns"]), 5)
        for value in ("example.com", "private", "abcdef", "Alice", self.s["threadId"], "boundPR"):
            self.assertNotIn(value, json.dumps(data))
        self.cfg["naming"]["max_context_chars"] = 256
        with self.assertRaises(ValueError):
            self.call("preview")
        self.cfg["naming"]["mode"] = "first"
        self.assertEqual(set(self.call("preview")["outbound"]), {"mode", "firstPrompt"})

    @patch("naming.http.client.HTTPSConnection")
    def test_api_only_by_explicit_permission(self, connection):
        self.cfg = settings.config()
        self.call("enroll")
        self.assertEqual(self.call("plan")["action"], "skip")
        with self.assertRaisesRegex(ValueError, "DEEPSEEK_API_KEY"):
            plan.execute("plan", self.s, self.cfg, self.now, True)
        connection.assert_not_called()
        os.environ["DEEPSEEK_API_KEY"] = "dummy"
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        answer = dict(keywords=["Parser"], topic="Support escapes", improve=True)
        choice = dict(finish_reason="stop", message=dict(content=json.dumps(answer)))
        response.read.return_value = json.dumps(dict(choices=[choice])).encode()
        proposal = plan.execute("plan", self.s, self.cfg, self.now, True)
        self.s["proposalId"] = proposal["proposalId"]
        self.assertEqual(proposal["title"], "Parser — Support escapes")
        self.assertEqual(self.call("check"), proposal)
        connection.assert_called_once_with("api.deepseek.com", timeout=20)
        method, path, body, headers = client.request.call_args.args
        self.assertEqual((method, path), ("POST", "/chat/completions"))
        self.assertEqual(headers["Authorization"], "Bearer dummy")
        self.assertEqual(json.loads(body)["model"], "deepseek-flash")
        self.assertNotIn(b"dummy", body)
        client.close.assert_called_once()

    @patch("naming.http.client.HTTPSConnection")
    def test_failed_requests_never_create_proposals(self, connection):
        self.cfg = settings.config()
        self.call("enroll")
        os.environ["DEEPSEEK_API_KEY"] = "dummy"
        response = connection.return_value.getresponse.return_value
        raw = '{"keywords":["Auth"],"topic":"Fix login","improve":false,"improve":true}'
        duplicate = dict(finish_reason="stop", message=dict(content=raw))
        for status, body in [(302, b""), (429, b""), (200, b"invalid"), (200, b'{"choices":[]}'),
                             (200, json.dumps(dict(choices=[duplicate])).encode())]:
            response.status = status
            response.read.return_value = body
            with self.assertRaises(ValueError):
                plan.execute("plan", self.s, self.cfg, self.now, True)
            self.assertEqual(self.call("check")["action"], "skip")

    def test_duplicate_fields_in_config_and_cli(self):
        cfg = self.home / "config.json"
        cfg.write_text('{"archive":{"merged":"preserve","merged":"1h"}}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            settings.config()
        cfg.unlink()
        bad = subprocess.run([sys.executable, "-B", str(SKILL / "scripts/plan.py"), "enroll"],
                             input=b'{"manual":true,"manual":false}', capture_output=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn(b"Duplicate", bad.stderr)


if __name__ == "__main__":
    unittest.main()
