"""Ready for pull request and Ready to merge: which category a session with commits or a pull request of yours is listed under."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import agent_board as ab
import pullrequests as prs

NOW = 1_800_000_000.0
MINE = "code-review:code-review"
GITLAB = prs.Remote("gitlab", "acme/maps")
PATH = "/srv/www/maps"


def session(i=1, state="done", opened=(), reviewed_at=0.0, skill=MINE, **kw):
    """A session that worked on the merge requests in `opened` and ran the review skill at `reviewed_at`."""
    kw.setdefault("remote", GITLAB)
    return ab.Session(id=f"id{i}", name=f"session {i}", state=state, cwd=PATH, project="maps", project_path=PATH, started_at=NOW - 9000, updated_at=NOW - i,
                      auto_tags=[ab.Tag(f"MR !{n}", "pr") for n in opened], skills={skill: reviewed_at} if reviewed_at else {}, **kw)


def mr(number, draft=True, created_at=NOW - 5000, head="", **kw):
    return prs.MyPr("gitlab", "acme/maps", number, f"MR {number}", f"https://gitlab.com/acme/maps/-/merge_requests/{number}", "master", head or f"branch-{number}",
                    draft=draft, created_at=created_at, **kw)


def board(sessions, mine=(), errors=(), loaded=True):
    b = ab.Board(ab.Meta(Path(tempfile.mkdtemp()) / "meta.json"), PATH, now=lambda: NOW)
    b.prs = prs.PrData(mine=list(mine), errors=list(errors), fetched_at=NOW, repos={GITLAB.key: PATH}) if loaded else None
    b.set_sessions(sessions)
    return b


def placed(sessions, mine=(), **kw):
    """The title each session is listed under."""
    return {s.id: title for title, _, items in board(sessions, mine, **kw).groups() for s in items}


class OnePullRequest(unittest.TestCase):
    def place(self, s, *mine):
        return placed([s], mine)["id1"]

    def test_an_unreviewed_draft_is_ready_for_pull_request(self):
        self.assertEqual(self.place(session(opened=[5]), mr(5)), "Ready for pull request")

    def test_a_reviewed_draft_is_ready_to_merge(self):
        self.assertEqual(self.place(session(opened=[5], reviewed_at=NOW - 100), mr(5)), "Ready to merge")

    def test_another_review_skill_does_not_count_until_it_is_in_the_settings(self):
        b = board([session(opened=[5], reviewed_at=NOW - 100, skill="other:code-review")], [mr(5)])
        self.assertEqual(b.groups()[0][0], "Ready for pull request")
        b.meta.set_setting("self_review_skills", f"/{MINE}, other:code-review")
        self.assertEqual(b.groups()[0][0], "Ready to merge")

    def test_a_question_does_not_keep_it_in_awaiting_input(self):
        s = session(state="blocked", opened=[5], reviewed_at=NOW - 100)
        self.assertEqual(self.place(s, mr(5)), "Ready to merge")
        self.assertIn("◆", ab.plain(ab.row_lines(board([s], [mr(5)]), s, 100, False)[0]))

    def test_a_working_session_stays_in_working(self):
        self.assertEqual(self.place(session(state="working", opened=[5], reviewed_at=NOW - 100), mr(5)), "Working")
        self.assertEqual(self.place(session(state="working", idle=True, opened=[5], reviewed_at=NOW - 100), mr(5)), "Ready to merge")

    def test_a_broken_one_that_was_reviewed_stays_where_it_was(self):
        s = session(state="blocked", opened=[5], reviewed_at=NOW - 100)
        self.assertEqual(self.place(s, mr(5, merge="conflict")), "Awaiting input")
        self.assertEqual(self.place(s, mr(5, checks="fail")), "Awaiting input")
        self.assertEqual(self.place(s, mr(5, unresolved=True)), "Ready to merge")  # your own review leaves threads

    def test_a_published_one_waits_for_its_reviewers_first(self):
        s = session(opened=[5], reviewed_at=NOW - 100)
        self.assertEqual(self.place(s, mr(5, draft=False)), "Completed")
        self.assertEqual(self.place(s, mr(5, draft=False, decision="approved")), "Ready to merge")
        self.assertEqual(self.place(session(opened=[5]), mr(5, draft=False)), "Ready for pull request")

    def test_a_merged_one_leaves_the_session_where_it_was(self):
        self.assertEqual(self.place(session(opened=[5], reviewed_at=NOW - 100)), "Completed")

    def test_the_same_number_in_another_repository_is_not_it(self):
        self.assertEqual(self.place(session(opened=[5], remote=prs.Remote("github", "acme/maps")), mr(5)), "Completed")

    def test_a_branch_is_enough_to_find_its_pull_request(self):
        self.assertEqual(self.place(session(branches={"814-choose": NOW - 8000}), mr(5, head="814-choose")), "Ready for pull request")

    def test_a_hidden_tag_takes_it_out(self):
        b = board([session(opened=[5])], [mr(5)])
        b.toggle_auto_tag("id1", "MR !5")
        self.assertEqual(b.groups()[0][0], "Completed")


class WhatAReviewCovers(unittest.TestCase):
    def test_every_pull_request_of_the_session(self):
        s = session(opened=[5, 6], reviewed_at=NOW - 100)
        self.assertEqual(placed([s], [mr(5), mr(6)])["id1"], "Ready to merge")

    def test_not_a_branch_started_after_it(self):
        s = session(opened=[5, 6], reviewed_at=NOW - 1000, branches={"b5": NOW - 4000, "b6": NOW - 500})
        self.assertEqual(placed([s], [mr(5, head="b5"), mr(6, head="b6", created_at=NOW - 400)])["id1"], "Ready for pull request")

    def test_a_branch_reviewed_before_its_pull_request_was_opened(self):
        s = session(opened=[5], reviewed_at=NOW - 1000, branches={"b5": NOW - 4000})
        self.assertEqual(placed([s], [mr(5, head="b5", created_at=NOW - 900)])["id1"], "Ready to merge")

    def test_a_pull_request_opened_later_from_an_unknown_branch(self):
        s = session(opened=[5], reviewed_at=NOW - 1000)
        self.assertEqual(placed([s], [mr(5, created_at=NOW - 900)])["id1"], "Ready for pull request")

    def test_a_review_by_another_session_counts(self):
        both = [session(1, opened=[5]), session(2, opened=[5], reviewed_at=NOW - 100)]
        self.assertEqual(placed(both, [mr(5)]), {"id1": "Ready to merge", "id2": "Ready to merge"})


class CommitsWithoutAPullRequest(unittest.TestCase):
    def local(self, pushed=False, **kw):
        return session(delivered=ab.Delivery("fix-it", pushed), **kw)

    def test_they_are_ready_for_a_pull_request(self):
        self.assertEqual(placed([self.local()])["id1"], "Ready for pull request")
        self.assertEqual(placed([self.local(reviewed_at=NOW - 10)])["id1"], "Ready for pull request")

    def test_they_outweigh_a_reviewed_draft(self):
        self.assertEqual(placed([self.local(opened=[5], reviewed_at=NOW - 10)], [mr(5)])["id1"], "Ready for pull request")

    def test_the_branch_of_an_open_pull_request_is_not_without_one(self):
        self.assertEqual(placed([self.local(pushed=True, reviewed_at=NOW - 10, branches={"fix-it": NOW - 9000})], [mr(5, head="fix-it")])["id1"], "Ready to merge")

    def test_a_pushed_branch_waits_until_the_pull_requests_are_known(self):
        self.assertEqual(placed([self.local(pushed=True)])["id1"], "Ready for pull request")
        self.assertEqual(placed([self.local(pushed=True)], loaded=False)["id1"], "Completed")
        self.assertEqual(placed([self.local(pushed=True)], errors=["GitLab (your MRs): timeout"])["id1"], "Completed")
        self.assertEqual(placed([self.local(pushed=False)], loaded=False)["id1"], "Ready for pull request")

    def test_a_pushed_branch_whose_reported_pull_request_is_closed(self):
        self.assertEqual(placed([self.local(pushed=True, opened=[5])])["id1"], "Completed")


class OnTheBoard(unittest.TestCase):
    def setUp(self):
        self.b = board([session(1, "blocked"), session(2, opened=[5], reviewed_at=NOW - 9), session(3, opened=[6]), session(4, "working"), session(5)], [mr(5), mr(6)])

    def test_the_order_of_the_categories(self):
        self.assertEqual([t for t, _, _ in self.b.groups()], ["Awaiting input", "Ready to merge", "Ready for pull request", "Working", "Completed"])

    def test_the_tab_numbers_follow_the_same_order(self):
        self.assertEqual([n for n, _ in ab.tab_numbers(self.b, "sessions")], [1, 1, 1, 1, 1])

    def test_later_wins(self):
        self.b.sel = "id2"
        self.b.handle("ctrl+d")
        self.assertEqual(self.b.groups()[-1][0], "Later")
        self.assertEqual(self.b.counts()["merge"], 0)

    def test_my_prs_calls_its_section_approved(self):
        self.assertIn(("ready", "Approved"), ab.MINE_GROUPS)

    def test_the_skills_are_a_setting(self):
        self.assertEqual(self.b.setting_text("self_review"), MINE)
        self.b._commit_setting("self_review", "a:b")
        self.assertEqual(self.b.meta.settings["self_review_skills"], "a:b")
        self.b._commit_setting("self_review", "")
        self.assertNotIn("self_review_skills", self.b.meta.settings)


class AfterARestart(unittest.TestCase):
    """Loading the pull requests takes half a minute with many of them: until then the board shows the ones of its last run."""

    def setUp(self):
        self.cache = Path(tempfile.mkdtemp()) / "sub" / "prs.json"
        self.sessions = [session(opened=[5], reviewed_at=NOW - 100)]

    def load(self, mine, errors=()):
        """One board that loads `mine` and exits."""
        b = board(self.sessions, loaded=False)
        data = prs.PrData(mine=mine, review=[prs.ReviewPr("gitlab", "acme/maps", 9, "theirs", "u", flags=("new",))], errors=list(errors), fetched_at=NOW, repos={GITLAB.key: PATH})
        with mock.patch.object(prs, "fetch_all", return_value=data):
            ab.PrLoader(b, cache_path=self.cache).refresh()
        return b

    def restart(self):
        b = board(self.sessions, loaded=False)
        ab.PrLoader(b, cache_path=self.cache)
        return b

    def test_the_categories_are_there_at_once(self):
        before = self.load([mr(5, requested=("ann",))])
        b = self.restart()
        self.assertEqual(b.groups()[0][0], "Ready to merge")
        self.assertEqual((b.prs.mine, b.prs.review, b.prs.fetched_at), (before.prs.mine, before.prs.review, NOW))

    def test_a_failed_load_keeps_the_last_good_one(self):
        self.load([mr(5)])
        self.load([], errors=["GitLab (your MRs): timeout"])
        self.assertEqual(len(self.restart().prs.mine), 1)

    def test_remembered_ones_are_not_merged_before_they_are_loaded_again(self):
        self.load([mr(5, draft=False, decision="approved", checks="pass")])
        b = self.restart()
        self.assertIn("still loading", b._merge_refusal(b.prs.mine[0]))
        b = self.load([mr(5, draft=False, decision="approved", checks="pass")])
        self.assertEqual(b._merge_refusal(b.prs.mine[0]), "")

    def test_no_file_or_a_broken_one_is_no_problem(self):
        self.assertIsNone(self.restart().prs)
        self.cache.parent.mkdir()
        for text in ("not json", "[]", '{"mine": [{"unknown": 1}]}'):
            self.cache.write_text(text)
            self.assertIsNone(self.restart().prs)


class SkillsInTheTranscript(unittest.TestCase):
    def setUp(self):
        self.file = Path(tempfile.mkdtemp()) / "t.jsonl"

    def write(self, *entries):
        self.file.write_text("".join(json.dumps(e) + "\n" for e in entries))
        return ab.HistoryLookup()(self.file.parent / "timeline.jsonl", str(self.file), None)

    @staticmethod
    def entry(kind, content, at="2026-12-30T10:00:00Z", **kw):
        return {"type": kind, "timestamp": at, "message": {"content": content}, **kw}

    def test_a_skill_claude_ran_and_one_you_typed(self):
        h = self.write(self.entry("assistant", [{"type": "tool_use", "name": "Skill", "input": {"skill": "a:one"}}]),
                       self.entry("user", "<command-message>b:two</command-message>\n<command-name>/b:two</command-name>", "2026-12-30T11:00:00Z"),
                       self.entry("user", "<command-name>/b:two</command-name>", "2026-12-30T12:00:00Z"))
        self.assertEqual(h.skills, {"a:one": ab.parse_iso("2026-12-30T10:00:00Z"), "b:two": ab.parse_iso("2026-12-30T12:00:00Z")})

    def test_a_skill_that_is_only_named_did_not_run(self):
        h = self.write(self.entry("user", "why did <command-name>/b:two</command-name> fail?"),
                       self.entry("user", [{"type": "tool_result", "content": "<command-name>/b:two</command-name>"}]),
                       {"type": "api-request-blob", "message": {"content": "<command-name>/b:two</command-name>"}})
        self.assertEqual(h.skills, {})

    def test_when_a_branch_was_first_seen(self):
        tree = {"cwd": f"{PATH}/.claude/worktrees/w", "gitBranch": "801-a"}
        h = self.write(self.entry("user", "x", **tree), self.entry("user", "y", "2026-12-30T11:00:00Z", **tree))
        self.assertEqual((h.branches, h.branch_started), (("801-a",), {"801-a": ab.parse_iso("2026-12-30T10:00:00Z")}))


class DeliveredCommits(unittest.TestCase):
    """Against a real repository: what git says about a session's branch."""

    def setUp(self):
        root = Path(tempfile.mkdtemp())
        self.repo = root / "repo"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(root / "origin.git")], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True)
        self.git("config", "user.email", "me@example.com")
        self.git("config", "user.name", "Me")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", str(root / "origin.git"))
        self.commit("start")
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "-b", "fix-it")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def commit(self, text, *args):
        (self.repo / "file.txt").write_text(text)
        self.git("add", ".")
        self.git("commit", "-q", "-m", text, *args)

    def look(self, *branches):
        return ab.DeliveryLookup()(str(self.repo), branches or ("fix-it",), NOW)

    def test_commits_ahead_of_the_default_branch(self):
        self.assertIsNone(self.look())
        self.commit("work")
        self.assertEqual(self.look(), ab.Delivery("fix-it", False))
        self.git("push", "-q", "origin", "fix-it")
        self.assertEqual(self.look(), ab.Delivery("fix-it", True))

    def test_only_the_newest_branch_counts(self):
        self.commit("work")
        self.git("branch", "newer", "main")
        self.assertIsNone(self.look("newer", "fix-it"))
        self.assertEqual(self.look("main", "HEAD", "fix-it"), ab.Delivery("fix-it", False))  # these are nobody's branch

    def test_a_deleted_branch_and_a_missing_folder(self):
        self.assertIsNone(self.look("gone"))
        self.assertIsNone(ab.DeliveryLookup()("/srv/www/nowhere", ("x",), NOW))

    def test_a_squash_merged_branch_is_done(self):
        self.commit("work")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--squash", "fix-it")
        self.git("commit", "-q", "-m", "squashed")
        self.git("push", "-q", "origin", "main")
        self.assertIsNone(self.look())

    def test_a_branch_deleted_on_the_remote_is_done(self):
        self.commit("work")
        self.git("push", "-q", "-u", "origin", "fix-it")
        self.git("push", "-q", "origin", "--delete", "fix-it")
        self.assertIsNone(self.look())

    def test_a_colleagues_branch_is_not_yours_to_open(self):
        self.commit("work", "--author", "Ann <ann@example.com>")
        self.assertIsNone(self.look())


if __name__ == "__main__":
    unittest.main()
