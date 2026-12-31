"""ctrl+d parks a session in the Later section at the bottom of the Sessions tab."""

import tempfile
import unittest
from pathlib import Path

import agent_board as ab

NOW = 1_800_000_000.0


def make(i, state="done", name="", project="scum-map", updated=0, **kw):
    path = f"/srv/www/{project}"
    return ab.Session(id=f"id{i}", name=name or f"session {i}", state=state, cwd=path, project=project, project_path=path,
                      started_at=NOW - 600, updated_at=NOW - updated, **kw)


def board(sessions):
    b = ab.Board(ab.Meta(Path(tempfile.mkdtemp()) / "meta.json"), "/srv/www/scum-map", now=lambda: NOW)
    b.set_sessions(sessions)
    return b


class Later(unittest.TestCase):
    def setUp(self):
        self.b = board([make(1, "working", "alpha"), make(2, "waiting", "beta", project="web-app", updated=60), make(3, "done", "gamma", updated=120)])

    def park(self, sid):
        self.b.sel = sid
        self.b.handle("ctrl+d")

    def titles(self):
        return [title for title, _, _ in self.b.groups()]

    def test_ctrl_d_moves_a_session_to_a_later_section_at_the_bottom(self):
        self.park("id1")
        self.assertEqual(self.titles()[-1], "Later")
        self.assertEqual([s.id for s in self.b.groups()[-1][2]], ["id1"])
        self.assertNotIn("id1", [s.id for _, _, items in self.b.groups()[:-1] for s in items])
        self.assertIn("moved to Later", self.b.msg)

    def test_ctrl_d_again_brings_it_back(self):
        self.park("id1")
        self.park("id1")
        self.assertNotIn("Later", self.titles())
        self.assertFalse(self.b.later(self.b.sessions[0]))

    def test_later_is_remembered(self):
        self.park("id3")
        self.assertTrue(ab.Meta(self.b.meta.path).get("id3")["later"])

    def test_the_later_section_is_last_when_grouped_by_project_too(self):
        self.park("id2")
        self.b.handle("ctrl+b")
        self.assertEqual(self.b.mode, "project")
        self.assertEqual(self.titles()[-1], "Later")
        self.assertEqual([s.id for s in self.b.groups()[-1][2]], ["id2"])

    def test_a_parked_session_that_needs_you_stays_in_later(self):
        self.park("id1")
        self.b.set_sessions([make(1, "waiting", "alpha"), make(2, "waiting", "beta", project="web-app", updated=60), make(3, "done", "gamma", updated=120)])
        self.assertEqual([s.id for s in self.b.groups()[-1][2]], ["id1"])

    def test_the_tab_numbers_leave_later_sessions_out(self):
        self.park("id2")
        self.assertEqual(self.b.counts(), {"awaiting": 0, "merge": 0, "pr": 0, "working": 1, "idle": 0, "done": 1})

    def test_pinned_or_later_never_both(self):
        self.b.sel = "id3"
        self.b.handle("ctrl+t")
        self.park("id3")
        s = self.b.sessions[2]
        self.assertTrue(self.b.later(s))
        self.assertFalse(self.b.pinned(s))
        self.b.handle("ctrl+t")  # a pin brings it back from Later
        self.assertTrue(self.b.pinned(s))
        self.assertFalse(self.b.later(s))

    def test_ctrl_d_without_a_selection_asks_for_one(self):
        self.b.sel = None
        self.b.handle("ctrl+d")
        self.assertIn("select a session first", self.b.msg)

    def test_a_later_row_is_dimmed_but_keeps_its_status_icon_colour(self):
        self.park("id2")
        (row,) = ab.row_lines(self.b, self.b.sessions[1], 110, False)
        styles = {text.strip(): style for text, style in row.segs if text.strip()}
        self.assertEqual(styles["◆"], "wait")
        self.assertEqual(styles["beta"], "dim")
        self.assertEqual(styles["web-app"], "faint")

    def test_the_later_section_is_drawn_open_under_its_heading(self):
        self.park("id1")
        lines = [ab.plain(l) for l in ab.compose(self.b, 110, 30)[0]]
        heading = next(i for i, l in enumerate(lines) if l.strip().startswith("Later"))
        self.assertIn("alpha", lines[heading + 1])

    def test_arrows_reach_the_later_section(self):
        self.park("id1")
        self.b.sel = None
        self.b.handle("end")
        self.assertIsNone(self.b.sel)  # end moves the caret in the prompt; walk down instead
        for _ in range(3):
            self.b.handle("down")
        self.assertEqual(self.b.sel, "id1")

    def test_the_help_lists_ctrl_d(self):
        self.assertIn("ctrl+d", [k for k, _ in ab.help_rows("status")])


if __name__ == "__main__":
    unittest.main()
