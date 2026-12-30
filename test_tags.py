"""Which tickets and pull requests a session worked on, and how its row shows them."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import agent_board as ab
import pullrequests as prs

NOW = 1_800_000_000.0
GITLAB = prs.Remote("gitlab", "acme/maps")
GITHUB = prs.Remote("github", "acme/web-app")
MR = "https://gitlab.com/acme/maps/-/merge_requests/"
ITEM = "https://gitlab.com/acme/maps/-/work_items/"


def labels(tags):
    return [t.label for t in tags]


def build(remote=GITLAB, history=None, live_branch="", **state):
    row = {"id": "s1", "name": state.pop("name", "a session"), "state": "working", "cwd": state.pop("cwd", "/srv/www/maps")}
    return ab.build_session(row, {"originCwd": "/srv/www/maps", **state}, live_branch, remote, history)


def make(i, tags=(), project="maps", **kw):
    path = f"/srv/www/{project}"
    return ab.Session(id=f"id{i}", name=f"session {i}", cwd=path, project=project, project_path=path, started_at=NOW - 600, updated_at=NOW,
                      auto_tags=list(tags), **kw)


def board(sessions):
    b = ab.Board(ab.Meta(Path(tempfile.mkdtemp()) / "meta.json"), "/srv/www/maps", now=lambda: NOW)
    b.set_sessions(sessions)
    return b


def tickets(*numbers):
    return [ab.Tag(f"Ticket: #{n}", "ticket") for n in numbers]


def merge_requests(*numbers):
    return [ab.Tag(f"MR !{n}", "pr") for n in numbers]


class TicketsInThePrompt(unittest.TestCase):
    def tags(self, prompt, remote=GITLAB):
        return labels(ab.derive_tags(prompt, remote=remote))

    def test_a_gitlab_work_item_is_a_ticket(self):
        self.assertEqual(self.tags(f"/wayfinder {ITEM}804"), ["Ticket: #804"])
        self.assertEqual(self.tags("see https://gitlab.com/acme/maps/-/issues/12#note_99"), ["Ticket: #12"])

    def test_a_github_issue_is_a_ticket(self):
        self.assertEqual(self.tags("fix https://github.com/acme/web-app/issues/77", GITHUB), ["Ticket: #77"])

    def test_a_short_number_is_a_ticket_only_on_gitlab(self):
        self.assertEqual(self.tags("Work on #804"), ["Ticket: #804"])
        self.assertEqual(self.tags("Work on #804", GITHUB), [])  # it can be a pull request there
        self.assertEqual(self.tags("Work on #804", None), [])

    def test_other_hash_numbers_are_not_tickets(self):
        self.assertEqual(self.tags("[Pasted text #1 +20 lines] per DR #2, AC#3, PR #4, colour #112233"), ["DR: #2", "MR !4"])

    def test_links_to_other_repositories_are_left_out(self):
        self.assertEqual(self.tags("log: https://github.com/doctrine/dbal/pull/6343, https://gitlab.com/other/maps/-/issues/3"), [])
        self.assertEqual(self.tags("[!9](https://gitlab.com/other/maps/-/merge_requests/9)"), [])  # nor by the link's text

    def test_the_repository_is_compared_without_case(self):
        self.assertEqual(self.tags("https://gitlab.com/Acme/Maps/-/issues/3"), ["Ticket: #3"])

    def test_only_the_request_itself_counts_not_what_is_pasted_under_it(self):
        self.assertEqual(self.tags("Work on BI-1 and\nBI-2\n\nThe log says BI-3, MR !44"), ["Ticket: BI-1", "Ticket: BI-2"])


class PullRequestWording(unittest.TestCase):
    def test_the_provider_decides_the_wording(self):
        self.assertEqual(labels(ab.derive_tags("fix PR 629", remote=GITLAB)), ["MR !629"])
        self.assertEqual(labels(ab.derive_tags("fix MR 629", remote=GITHUB)), ["PR #629"])

    def test_without_a_known_remote_the_text_decides(self):
        self.assertEqual(labels(ab.derive_tags(f"{MR}5 and https://github.com/a/b/pull/6")), ["MR !5", "PR #6"])

    def test_the_label_gives_back_its_kind(self):
        self.assertEqual((ab.tag_kind("MR !629"), ab.tag_kind("PR #5")), ("pr", "pr"))


class WhatASessionWorkedOn(unittest.TestCase):
    def test_pull_requests_come_from_the_reports_newest_first_then_the_prompt(self):
        s = build(intent="fix MR !3", history=ab.History(prs=("MR !9", "MR !7")))
        self.assertEqual(labels(s.auto_tags), ["MR !9", "MR !7", "MR !3"])

    def test_the_summary_line_counts_as_the_latest_report(self):
        s = build(detail="opened !12", history=ab.History(prs=("MR !9",)))
        self.assertEqual(labels(s.auto_tags), ["MR !12", "MR !9"])

    def test_tickets_adrs_and_reviews_in_a_report_are_only_mentions(self):
        self.assertEqual(build(detail="code review done; ADR-0004 and BI-7 may need work").auto_tags, [])

    def test_the_starting_ticket_comes_first_then_the_newest_branch(self):
        s = build(intent=f"/triage {ITEM}802", history=ab.History(branches=("797-move-notes", "worktree-790-old")))
        self.assertEqual(labels(s.auto_tags), ["Ticket: #802", "Ticket: #797", "Ticket: #790"])

    def test_the_branch_checked_out_now_is_the_newest(self):
        s = build(cwd="/srv/www/maps/.claude/worktrees/x", live_branch="805-now", worktreeBranch="worktree-801-first", history=ab.History(branches=("797-before",)))
        self.assertEqual(labels(s.auto_tags), ["Ticket: #805", "Ticket: #801", "Ticket: #797"])


class TicketInABranch(unittest.TestCase):
    def test_a_number_that_opens_a_branch_name(self):
        for branch in ("817-hide-log", "worktree-817-hide-log", "fix/817-hide-log"):
            self.assertEqual(prs.branch_ticket(branch), "#817", branch)

    def test_a_jira_key_wins(self):
        self.assertEqual(prs.branch_ticket("task+BI-5008-split"), "BI-5008")

    def test_dates_versions_and_plain_names_have_none(self):
        for branch in ("2026-12-30-notes", "8-4-upgrade", "fix/build-node-22", "worktree-docs-12", "2fa-login", "master", "agent-a0a4fbaec725e8d05", "worktree-x", ""):
            self.assertEqual(prs.branch_ticket(branch), "", branch)

    def test_an_adr_key_is_not_a_ticket(self):
        self.assertEqual(labels(build(live_branch="BE-0012-events").auto_tags), [])


class HistoryFiles(unittest.TestCase):
    """Claude Code keeps every turn report in timeline.jsonl and the branch of every step in the transcript."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.timeline, self.transcript = self.dir / "timeline.jsonl", self.dir / "t.jsonl"
        self.lookup = ab.HistoryLookup()

    def report(self, text="", detail=""):
        with self.timeline.open("a") as f:
            f.write(json.dumps({"detail": detail, "text": text}) + "\n")

    def step(self, branch, cwd="/srv/www/maps/.claude/worktrees/w"):
        with self.transcript.open("a") as f:
            f.write(json.dumps({"type": "user", "cwd": cwd, "gitBranch": branch}) + "\n")

    def read(self, remote=GITLAB):
        return self.lookup(self.timeline, str(self.transcript), remote)

    def test_the_last_reported_pull_request_comes_first(self):
        self.report(f"opened [!5]({MR}5)")
        self.report(detail="MR !6 is up")
        self.report("back to MR !5; [!9](https://gitlab.com/other/x/-/merge_requests/9) is not ours")
        self.assertEqual(self.read().prs, ("MR !5", "MR !6"))

    def test_branches_of_worktrees_newest_first(self):
        for branch in ("801-a", "802-b", "801-a"):
            self.step(branch)
        self.step("999-someone-else", cwd="/srv/www/maps")  # the main checkout's branch says nothing about one session
        self.assertEqual(self.read().branches, ("801-a", "802-b"))

    def test_later_lines_are_picked_up_and_a_half_written_one_waits(self):
        self.report("opened !55")
        self.read()
        self.report("opened !66")
        with self.timeline.open("a") as f:
            f.write('{"detail": "opened !7')
        self.assertEqual(self.read().prs, ("MR !66", "MR !55"))
        with self.timeline.open("a") as f:
            f.write('7"}\n')
        self.assertEqual(self.read().prs, ("MR !77", "MR !66", "MR !55"))

    def test_a_replaced_file_is_read_again_from_the_start(self):
        self.report("opened !55 and !56, a longer line than the next one")
        self.read()
        self.timeline.write_text(json.dumps({"text": "!66"}) + "\n")
        self.assertEqual(self.read().prs, ("MR !66",))

    def test_missing_files_and_broken_lines_are_no_problem(self):
        self.assertEqual(self.read(), ab.History())
        self.timeline.write_text("not json\n[1]\n")
        self.assertEqual(self.read(), ab.History())

    def test_load_sessions_reads_them(self):
        job = self.dir / "abc12345"
        job.mkdir()
        self.timeline = job / "timeline.jsonl"
        self.report("opened !55")
        self.step("801-a")
        (job / "state.json").write_text(json.dumps({"intent": "Work on #7", "originCwd": "/srv/www/maps", "linkScanPath": str(self.transcript)}))
        rows = [{"id": "abc12345", "name": "x", "state": "done", "cwd": "/srv/www/maps"}]
        [s] = ab.load_sessions(run=lambda *a, **k: SimpleNamespace(stdout=json.dumps(rows)), jobs_dir=self.dir, remotes=lambda path: GITLAB)
        self.assertEqual(labels(s.auto_tags), ["Ticket: #7", "Ticket: #801", "MR !55"])


class RemoteLookups(unittest.TestCase):
    def test_git_is_asked_once_per_project(self):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return SimpleNamespace(returncode=0, stdout="git@gitlab.com:acme/maps.git\n")

        lookup = ab.RemoteLookup(run, now=lambda: NOW)
        self.assertEqual([lookup("/srv/www/maps"), lookup("/srv/www/maps"), lookup("")], [GITLAB, GITLAB, None])
        self.assertEqual(len(calls), 1)


class TwoOfAKindOnTheRow(unittest.TestCase):
    def row(self, b, width=140):
        return ab.plain(ab.row_lines(b, b.sessions[0], width, False)[0])

    def test_the_rest_becomes_a_count_after_its_own_kind(self):
        b = board([make(1, tickets(1, 2, 3) + merge_requests(*range(20, 33)))])
        self.assertIn(" Ticket: #1   Ticket: #2   +1   MR !20   MR !21   +11 ", self.row(b))

    def test_two_need_no_count(self):
        self.assertNotIn("+", self.row(board([make(1, tickets(1, 2))])))

    def test_a_hidden_number_is_found_by_every_spelling(self):
        b = board([make(1, tickets(1, 2, 764) + merge_requests(20, 21, 591)), make(2)])
        for query in ("591", "!591", "#591", "MR !591", "PR #591", "764", "#764", "ticket: #764"):
            b.query = query
            self.assertEqual([s.id for s in b.sessions if b.matches(s)], ["id1"], query)

    def test_the_number_you_search_for_moves_out_of_the_count(self):
        b = board([make(1, merge_requests(20, 21, 22, 591))])
        b.query = "#591"
        self.assertIn(" MR !591   MR !20   +2 ", self.row(b))

    def test_the_count_has_the_colour_of_its_kind(self):
        self.assertIn(ab.tag_style(ab.shown_tags(tickets(1, 2, 3))[-1]), ab._theme())


class HidingATag(unittest.TestCase):
    """ctrl+g unchecks a tag the board got wrong; it stays off, and can be checked again."""

    def setUp(self):
        self.b = board([make(1, tickets(404) + merge_requests(5))])
        self.b.sel = "id1"
        self.b.handle("ctrl+g")
        for c in "404":
            self.b.handle("char", c)

    def test_it_is_listed_after_your_own_tags(self):
        self.assertEqual(self.b.tagpicker_items(), [("auto", "Ticket: #404"), ("create", "404")])  # the match comes first
        self.b.handle("ctrl+u")
        self.assertEqual([label for _, label in self.b.tagpicker_items()], self.b.meta.library + ["Ticket: #404", "MR !5"])

    def test_enter_hides_it_and_enter_again_brings_it_back(self):
        self.b.handle("enter")
        self.assertEqual(labels(self.b.tags_of(self.b.sessions[0])), ["MR !5"])
        self.assertIn("[ ]  Ticket: #404", "\n".join(ab.plain(line) for line in ab.compose(self.b, 110, 40)[0]))
        self.b.handle("enter")
        self.assertEqual(labels(self.b.tags_of(self.b.sessions[0])), ["Ticket: #404", "MR !5"])

    def test_it_stays_hidden_after_a_refresh_and_a_restart(self):
        self.b.handle("enter")
        self.b.set_sessions([make(1, tickets(404))])
        self.assertEqual(self.b.tags_of(self.b.sessions[0]), [])
        again = ab.Board(ab.Meta(self.b.meta.path), "/srv/www/maps", now=lambda: NOW)
        again.set_sessions([make(1, tickets(404))])
        self.assertEqual(again.tags_of(again.sessions[0]), [])

    def test_it_can_be_neither_renamed_nor_deleted(self):
        self.b.handle("ctrl+r")
        self.b.handle("ctrl+x")
        self.assertEqual((self.b.tagpicker["rename"], self.b.tagpicker["delete"]), (None, None))

    def test_a_hidden_ticket_no_longer_links_its_pull_requests(self):
        pr = prs.MyPr("gitlab", "acme/maps", 8, "Page", "", head="404-page", ticket="#404")
        self.b.prs = prs.PrData(mine=[pr], repos={"gitlab:acme/maps": "/srv/www/maps"})
        self.assertEqual(len(self.b.linked_sessions(pr)), 1)
        self.b.handle("enter")
        self.assertEqual(self.b.linked_sessions(pr), [])


class OldRememberedTags(unittest.TestCase):
    def test_tags_saved_by_earlier_versions_are_dropped_and_yours_stay(self):
        path = Path(tempfile.mkdtemp()) / "meta.json"
        path.write_text(json.dumps({"sessions": {"id1": {"seen": [["PR #6343", "pr"]], "prs": [6343], "tags": ["Bug"]}, "id2": {"prs": [1]}}}))
        b = ab.Board(ab.Meta(path), "/srv/www/maps", now=lambda: NOW)
        b.set_sessions([make(1, tickets(7))])
        self.assertEqual(labels(b.tags_of(b.sessions[0])), ["Ticket: #7", "Bug"])
        self.assertEqual(b.meta.sessions, {"id1": {"tags": ["Bug"]}})


class GitlabTicketLinks(unittest.TestCase):
    def test_a_merge_request_takes_its_ticket_from_its_branch(self):
        mr = {"iid": 634, "title": "Sell Premium", "source_branch": "764-premium", "web_url": MR + "634"}
        self.assertEqual(prs.gitlab_my_pr(mr, {}, {}).ticket, "#764")

    def test_it_links_the_sessions_on_that_ticket(self):
        b = board([make(1, tickets(764)), make(2, merge_requests(634)), make(3)])
        pr = prs.MyPr("gitlab", "acme/maps", 634, "Sell Premium", "", ticket="#764")
        b.prs = prs.PrData(mine=[pr], repos={"gitlab:acme/maps": "/srv/www/maps"})
        self.assertEqual([s.id for s in b.linked_sessions(pr)], ["id1", "id2"])


class PromptPreview(unittest.TestCase):
    def test_the_hint_shows_what_the_session_will_be_tagged_with(self):
        b = board([make(1, remote=GITLAB)])
        b.input = "Work on #804"
        self.assertIn(" Ticket: #804 ", "\n".join(ab.plain(line) for line in ab.compose(b, 140, 30)[0]))


if __name__ == "__main__":
    unittest.main()
