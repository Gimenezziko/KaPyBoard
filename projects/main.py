"""KaPyBoard - Terminal Kanban Board Application (Version 1).

Usage:
    cd projects
    python main.py

Requirements:
    Python 3.10+ (Standard library only, zero external dependencies).
"""
import sys
from pathlib import Path

# Ensure the projects directory is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models import Project
from UI.layout import Layout
from storage import JsonRepository
from UI.screens import MainMenu
from UI.terminal import Terminal


class App:
    """Shared application state holding runtime settings and persistence repository."""

    def __init__(self):
        self.term = None
        self.layout = Layout()
        self.storage = JsonRepository(base_dir=PROJECT_ROOT)
        self.project = None


def main():
    app = App()
    try:
        with Terminal() as app.term:
            MainMenu(app).run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
