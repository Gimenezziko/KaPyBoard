# KaPyBoard (KPB) — Version 1.1

**Personal Project and Task Management System (PTMS)**  
*IT121AL - Computer Programming 2 (Object-Oriented Programming in Python) Capstone Project*

---

## 1. Project Overview
**KaPyBoard** is a terminal-based personal Kanban board application inspired by tools like Trello and Notion. Built specifically for simplicity, performance, and keyboard-centric productivity, KaPyBoard allows users to organize personal workflows into customizable boards, tasks, and checklists directly from the terminal without external dependencies or heavy GUI overhead.

---

## 2. Key Features

- **Interactive Terminal UI (TUI):**
  - Smooth, flicker-free ANSI canvas rendering.
  - Arrow-key navigation (`UP`, `DOWN`, `LEFT`, `RIGHT`), `Enter` to open/select, and `Esc` to go back or cancel.
  - Responsive terminal layout with dynamic resize detection.
- **Kanban Workspace Management:**
  - Create and edit project titles inline.
  - Add, navigate, **rename** (by board number), and delete workflow boards/columns (e.g., *To-Do*, *In Progress*, *Done*).
  - Press `Enter` on any board to open its task list directly.
- **Task, Priority & Due Date Management:**
  - Create, delete, and toggle tasks (`[x]` / `[ ]`) inside each board's full-screen task list (`TaskScreen`).
  - Completed tasks display progress counts (`x/y done`) and appear dimmed on the Kanban board overview.
  - Assign task **Priority** (`1–10` or `Low`, `Medium`, `High`) and **Due Date** (`YYYY-MM-DD` validated via step-by-step Year, Month, Day prompts).
- **Safer JSON Persistence & File Management:**
  - **Dedicated Save & Automatic Export:** Saving a project persists it to project_saves/ and automatically exports a copy to project_exports/project_json/.
  - **Safer Persistence:** Safe file writes (via temporary files and os.replace) to prevent corrupted saves.
  - **Load Project Screen:** Dynamic project listing (displaying project names cleanly without .json extensions).
  - **Delete Project & RETURN Controls:** Placed outside the bottom-right border of the load screen with safe file deletion.
  - **Folder-Based JSON Import:** Checks project_imports/ for .json files and imports them directly into project_saves/ without external file dialogs.
  - **Folder-Based JSON Export:** Standalone export option on the main menu to automatically export the active or selected project to project_exports/project_json/.

---

## 3. Object-Oriented Programming (OOP) Architecture

KaPyBoard is structured around formal OOP principles:

| OOP Principle | Implementation in KaPyBoard | Domain Benefit |
| :--- | :--- | :--- |
| **Encapsulation** | `Titled` base class with `@property` / `@title.setter` (`MAX_LEN = 40`, non-empty) plus `PersonalTask` `@priority` (`1–10` or `Low/Medium/High`) and `@due_date` (`YYYY-MM-DD`) setters. | Prevents corrupted or invalid entity states across the system. |
| **Inheritance** | `Task(Titled)`, `PersonalTask(Task)`, `ChecklistItem(Titled)`, `Column(Titled)`, `Project(Titled)`, and `KPBException` hierarchy. | Promotes clean hierarchy, code reusability, and intuitive class models. |
| **Polymorphism** | `PersonalTask` overrides `details()` and `is_completed()`, and provides `toggle()` for task completion state. | Allows UI components to interact with task objects through a unified interface. |
| **Composition & Aggregation** | `Project` contains `Board`; `Board` manages `Column`s; `Column` owns `PersonalTask`s; `PersonalTask` owns `ChecklistItem`s. | Faithfully models the structural containment hierarchy of a Kanban board. |
| **Custom Exceptions** | `KPBException`, `ValidationError`, `InvalidBoardStateError`, `PersistenceError`, `ProjectNotFoundError`, `CorruptDataError`. | Provides robust domain error handling that prevents runtime CLI crashes. |

---

## 4. Project Directory Structure

```text
KaPyBoard/
├── run_kapyboard.bat          # Launcher (WINDOWS ONLY)
├── README.md                  # Project documentation & defense guide
├── LICENSE                    # Project license (MIT License moment)
└── projects/
    ├── main.py                # Main application entry point & App state
    ├── Exception.py           # Custom exception hierarchy (Module 10 Capstone requirement)
    ├── models.py              # Domain models (OOP inheritance, encapsulation, polymorphism)
    ├── storage.py             # JSON persistence engine
    ├── project_saves          # Saved JSON project files
    ├── project_exports        # Exported project JSON files
    ├── project_imports        # Folder for JSON files to import
    └── UI/
        ├── layout.py          # Three-column board layout (The Kanban Board Layout inspired by Notion/Trello)
        ├── terminal.py        # ANSI Canvas, raw input handling, screen buffer
        └── screens.py         # All Screen codes (MainMenu, ProjectScreen, TaskScreen, LoadScreen, HelpScreen)
```

---

## 5. System Requirements & Installation

- **Language:** Python 3.10 or newer (tested on Python 3.13)
- **Dependencies:** None (100% Python Standard Library: `os`, `sys`, `json`, `datetime`, `pathlib`, `tempfile`, `msvcrt`/`termios`)
- **Supported OS:** Windows 10/11 (CONFIRMED), Linux(UNTESTED), macOS(UNTESTED)

### How to Run

#### Option A: Windows Batch File (Recommended)
Double-click `run_kapyboard.bat` in the repository root, or execute:
```cmd
run_kapyboard.bat
```

#### Option B: Visual Studio Code (VSC)
Run `projects/main.py` via VSC (Python required).

---

## 6. Controls & Keybinds

| Screen | Keybind | Action |
| :--- | :--- | :--- |
| **All Screens** | `DOWN-arrow` / `UP-arrow` / `<` / `>` | Navigate menu items, boards, and tasks |
| | `Enter` | Select menu option / Open board task list / Confirm edit |
| | `Esc` | Go back to previous screen / Cancel editing |
| **Main Menu** | `Import project` | Automatically import JSON project files from `project_imports/` |
| | `Export project` | Export active or selected project to `project_exports/project_json/` |
| | `Help` | View full keyboard navigation and controls guide |
| **Load Screen** | `DOWN-arrow` past last project | Jump to bottom buttons (`Delete project` \| `RETURN`) |
| | `Enter` on project | Load and open selected project |
| | `D` or `Delete project` | Enter project deletion mode (highlighted in red) |
| | `RETURN` | Return to main menu |
| **Project Board** | `Enter` on board | Open that board's task list (`TaskScreen`) |
| | `DOWN-arrow` from boards | Jump to bottom command bar |
| | `Add Board` | Create an additional workflow column |
| | `Delete Board` | Remove a column (minimum 1 column enforced) |
| | `Rename Board` | Choose a board number (`1–N`) and enter a new board name |
| | `Save Project` | Persist project state to JSON in `project_saves/` |
| **Task List** | `Space` / `Enter` | Toggle task completion (`[x]` / `[ ]`) |
| | `DOWN-arrow` to Bottom Bar | Navigate to `Add list`, `Delete lists`, `Edit Priority & Due Date`, `RETURN` |
| | `Add list` | Prompt and add a new task to the current board |
| | `Delete lists` | Enter task deletion mode |
| | `Edit Priority & Due Date` | Edit selected task priority (`1–10` or `Low/Medium/High`) and due date (Year / Month / Day; blank year clears) |
| | `RETURN` | Return to project board |

---

## 7. AI Usage Disclosure

In compliance with the IT121AL AI Use Guidelines:
- **AI Tool Used:** Gemini 3.8 Flash
- **Purpose:** Architecture refactoring, atomic persistence implementation, file dialog integration, and technical documentation drafting.
- **Verification:** All code, classes, methods, and UI interactions were reviewed and verified against the course rubric and requirements.
