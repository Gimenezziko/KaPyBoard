"""Automated unit test suite for KaPyBoard (IT121AL OOP Capstone)."""

import sys
import tempfile
import unittest
from pathlib import Path

PROJECTS_DIR = Path(__file__).resolve().parents[1]
if str(PROJECTS_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECTS_DIR))

from Exception import (
    CorruptDataError,
    InvalidBoardStateError,
    ProjectNotFoundError,
    ValidationError,
)
from models import MAX_BOARDS, MAX_LEN, Board, Column, PersonalTask, Project, Task
from storage import JsonRepository
from UI.layout import Layout
from UI.terminal import Canvas
import UI.screens as screens


class _FakeTerm:
    """Minimal headless terminal double for UI screen testing."""

    def __init__(self, width=80, height=24, keys=None):
        self.width = width
        self.height = height
        self.keys = list(keys or [])

    def canvas(self):
        return Canvas(self.width, self.height)

    def draw(self, canvas):
        pass

    def key(self):
        return self.keys.pop(0) if self.keys else "ESC"


class _FakeApp:
    """Minimal application container for UI screen testing."""

    def __init__(self, project, repo, width=80, height=24, keys=None):
        self.project = project
        self.storage = repo
        self.layout = Layout()
        self.term = _FakeTerm(width, height, keys)


class TestModelsAndOOP(unittest.TestCase):
    """Unit tests covering encapsulation, abstraction, polymorphism, and board rules."""

    def test_01_title_encapsulation_rejects_empty_and_overlong(self):
        project = Project("  Clean Title  ")
        self.assertEqual(project.title, "Clean Title")

        with self.assertRaises(ValidationError):
            Project("")
        with self.assertRaises(ValidationError):
            Project("x" * (MAX_LEN + 1))

    def test_02_task_is_abstract_base_class(self):
        with self.assertRaises(TypeError):
            Task("Cannot instantiate abstract Task directly")
        self.assertTrue(issubclass(PersonalTask, Task))

    def test_03_priority_accepts_numbers_and_case_insensitive_levels(self):
        task = PersonalTask("Write tests")
        self.assertEqual(task.priority, "Medium")

        for raw, expected in [(1, "1"), (10, "10"), ("7", "7"), ("low", "Low"), ("HIGH", "High")]:
            task.priority = raw
            self.assertEqual(task.priority, expected)

    def test_04_priority_rejects_invalid_values(self):
        task = PersonalTask("Write tests")
        for invalid in (0, 11, True, "", "urgent"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValidationError):
                    task.priority = invalid

    def test_05_due_date_validates_calendar_and_clears(self):
        task = PersonalTask("Submit capstone", due_date="2026-12-15")
        self.assertEqual(task.due_date, "2026-12-15")

        with self.assertRaises(ValidationError):
            task.due_date = "2026-02-30"
        with self.assertRaises(ValidationError):
            task.due_date = "12-15-2026"

        task.due_date = ""
        self.assertIsNone(task.due_date)

    def test_06_task_toggle_and_polymorphic_details(self):
        task = PersonalTask("Prepare defense")
        self.assertFalse(task.is_completed())
        self.assertEqual(task.details(), "no list items yet")

        task.toggle()
        self.assertTrue(task.is_completed())
        self.assertEqual(task.details(), "done")

    def test_07_board_column_limits_and_rename(self):
        board = Board(["To-Do"])
        with self.assertRaises(InvalidBoardStateError):
            board.remove_column(0)

        board.rename_column(0, "Backlog")
        self.assertEqual(board.columns[0].title, "Backlog")
        with self.assertRaises(InvalidBoardStateError):
            board.rename_column(5, "Missing")

        for i in range(1, MAX_BOARDS):
            board.add_column(f"Col {i}")
        with self.assertRaises(InvalidBoardStateError):
            board.add_column("Overflow")


class TestPersistence(unittest.TestCase):
    """Unit tests covering JSON save, load, backward compatibility, and error handling."""

    def test_08_save_and_load_roundtrip_preserves_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = JsonRepository(base_dir=tmpdir)
            project = Project("KaPyBoard v1.1")
            task = project.board.columns[0].add_task("Finish README")
            task.priority = "9"
            task.due_date = "2026-12-01"
            task.toggle()

            saved_name = repo.save_project(project)
            loaded = repo.load_project(saved_name)
            loaded_task = loaded.board.columns[0].tasks[0]

            self.assertEqual(loaded.title, "KaPyBoard v1.1")
            self.assertEqual(loaded_task.priority, "9")
            self.assertEqual(loaded_task.due_date, "2026-12-01")
            self.assertTrue(loaded_task.is_completed())
            self.assertTrue((Path(tmpdir) / "project_exports" / "project_json" / f"{saved_name}.json").exists())

    def test_09_from_dict_backward_compatible_without_done_key(self):
        legacy_done = PersonalTask.from_dict({
            "title": "Legacy Done",
            "items": [{"title": "Step 1", "done": True}],
        })
        legacy_wip = PersonalTask.from_dict({
            "title": "Legacy WIP",
            "items": [{"title": "Step 1", "done": False}],
        })
        self.assertTrue(legacy_done.is_completed())
        self.assertFalse(legacy_wip.is_completed())

    def test_10_missing_and_corrupt_files_raise_domain_exceptions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = JsonRepository(base_dir=tmpdir)
            with self.assertRaises(ProjectNotFoundError):
                repo.load_project("does_not_exist")

            corrupt_path = Path(tmpdir) / "project_saves" / "broken.json"
            corrupt_path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(CorruptDataError):
                repo.load_project("broken")

            repo.delete_project("broken")
            self.assertFalse(corrupt_path.exists())


class TestUIScreens(unittest.TestCase):
    """Unit tests verifying 2-screen navigation, task metadata prompts, and rendering."""

    def test_11_project_screen_enter_opens_task_screen_directly(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = JsonRepository(base_dir=tmpdir)
            app = _FakeApp(Project("Flow"), repo, keys=["ENTER", "ESC", "ESC"])
            screens.ProjectScreen(app).run()
            self.assertEqual(app.term.keys, [])

    def test_12_task_screen_add_toggle_and_edit_priority_due_date(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = JsonRepository(base_dir=tmpdir)
            col = Column("To-Do")
            app = _FakeApp(Project("Flow"), repo)
            ts = screens.TaskScreen(app, col)

            # Pressing Delete lists on empty board must not exit screen
            ts.focus, ts.bar_index = "bar", 1
            self.assertFalse(ts.key("ENTER"))
            self.assertFalse(ts.deleting)

            # Add task
            ts.bar_index = 0
            ts.ask = lambda label, text="": "Demo Task"
            self.assertFalse(ts.key("ENTER"))
            self.assertEqual(len(col.tasks), 1)

            # Toggle completion
            ts.focus = "list"
            self.assertFalse(ts.key(" "))
            self.assertTrue(col.tasks[0].is_completed())

            # Edit Priority & Due Date
            answers = iter(["high", "2026", "12", "5"])
            ts.ask = lambda label, text="": next(answers)
            ts.focus, ts.bar_index = "bar", 2
            self.assertFalse(ts.key("ENTER"))
            self.assertEqual(col.tasks[0].priority, "High")
            self.assertEqual(col.tasks[0].due_date, "2026-12-05")


if __name__ == "__main__":
    unittest.main()
