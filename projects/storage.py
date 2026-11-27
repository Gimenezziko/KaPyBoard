"""JSON Persistence Layer for KaPyBoard.

Provides atomic file storage for projects in project_saves, automatic exports
to project_exports/project_json, and automatic imports from project_imports.
"""
import json
import os
import re
import tempfile
from pathlib import Path

from Exception import (
    CorruptDataError,
    PersistenceError,
    ProjectNotFoundError,
)
from models import Project

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = {
    "con", "prn", "aux", "nul",
    *(f"com{n}" for n in range(1, 10)),
    *(f"lpt{n}" for n in range(1, 10)),
}


def sanitize_filename(name):
    """Convert an arbitrary title string into a safe file name without extension."""
    if not name:
        return "project"
    name = str(name).strip()
    if name.lower().endswith(".json"):
        name = name[:-5].strip()
    cleaned = _INVALID_FILENAME_CHARS.sub("_", name).strip(". ")
    if not cleaned:
        cleaned = "project"
    if cleaned.split(".")[0].lower() in _RESERVED_NAMES:
        cleaned = "_" + cleaned
    return cleaned[:40]


class JsonRepository:
    """Manages reading, writing, exporting, and importing project JSON files."""

    def __init__(self, base_dir=None, saves_dir=None):
        if base_dir is None:
            if saves_dir is not None:
                self.base_dir = Path(saves_dir).resolve().parent
            else:
                self.base_dir = Path(__file__).resolve().parent
        else:
            self.base_dir = Path(base_dir).resolve()

        self.saves_dir = Path(saves_dir).resolve() if saves_dir else self.base_dir / "project_saves"
        self.exports_dir = self.base_dir / "project_exports" / "project_json"
        self.imports_dir = self.base_dir / "project_imports"

        self.saves_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.imports_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def sanitize_filename(name):
        """Expose sanitization helper on repository instance/class."""
        return sanitize_filename(name)

    def list_projects(self):
        """Return the names of all saved projects without the .json extension."""
        try:
            if not self.saves_dir.exists():
                return []
            return sorted(
                [p.stem for p in self.saves_dir.glob("*.json") if p.is_file()],
                key=str.lower
            )
        except OSError as error:
            raise PersistenceError(f"Could not read saves directory: {error}") from error

    def save_project(self, project, filename=None):
        """Atomically persist a project to disk in project_saves and export to project_exports/project_json."""
        self.saves_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)

        raw_name = filename if filename else project.title
        base_name = sanitize_filename(raw_name)
        target_path = self.saves_dir / f"{base_name}.json"
        export_path = self.exports_dir / f"{base_name}.json"

        try:
            data = project.to_dict()
        except Exception as error:
            raise PersistenceError(f"Failed to serialize project: {error}") from error

        temp_file = None
        try:
            fd, temp_file = tempfile.mkstemp(
                dir=self.saves_dir,
                prefix=".kpb_save_",
                suffix=".tmp"
            )
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_file, target_path)
            temp_file = None

            # Automatically export to project_exports/project_json
            with export_path.open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            return base_name
        except OSError as error:
            try:
                if temp_file is not None and os.path.exists(temp_file):
                    with open(target_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    with open(export_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                    return base_name
            except Exception:
                pass
            raise PersistenceError(f"Failed to save project '{base_name}': {error}") from error
        finally:
            if temp_file is not None and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except OSError:
                    pass

    def export_project(self, project, filename=None):
        """Export project to project_exports/project_json."""
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        raw_name = filename if filename else project.title
        base_name = sanitize_filename(raw_name)
        export_path = self.exports_dir / f"{base_name}.json"

        try:
            with export_path.open("w", encoding="utf-8") as f:
                json.dump(project.to_dict(), f, indent=2, ensure_ascii=False)
            return base_name
        except OSError as error:
            raise PersistenceError(f"Failed to export project: {error}") from error

    def load_project(self, name):
        """Load and reconstruct a project from a JSON save file."""
        base_name = name[:-5] if name.lower().endswith(".json") else name
        file_path = self.saves_dir / f"{base_name}.json"

        if not file_path.exists():
            raise ProjectNotFoundError(f"Project '{base_name}' was not found.")

        try:
            with file_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise CorruptDataError(f"Save file '{base_name}.json' contains corrupted JSON: {error}") from error
        except OSError as error:
            raise PersistenceError(f"Failed to read '{base_name}.json': {error}") from error

        try:
            return Project.from_dict(data)
        except Exception as error:
            raise CorruptDataError(f"Invalid project data in '{base_name}.json': {error}") from error

    def delete_project(self, name):
        """Delete a saved project file from disk."""
        base_name = name[:-5] if name.lower().endswith(".json") else name
        file_path = self.saves_dir / f"{base_name}.json"
        export_path = self.exports_dir / f"{base_name}.json"

        deleted = False
        if file_path.exists():
            try:
                file_path.unlink()
                deleted = True
            except OSError as error:
                raise PersistenceError(f"Failed to delete '{base_name}.json': {error}") from error

        if export_path.exists():
            try:
                export_path.unlink()
            except OSError:
                pass

        return deleted

    def list_import_files(self):
        """Check and return all .json files available in project_imports."""
        try:
            if not self.imports_dir.exists():
                return []
            return sorted(
                [p.name for p in self.imports_dir.glob("*.json") if p.is_file()],
                key=str.lower
            )
        except OSError:
            return []

    def import_from_imports_folder(self, filename=None):
        """Import JSON files from project_imports into project_saves."""
        available = self.list_import_files()
        if not available:
            return []

        targets = [filename] if filename and filename in available else available
        imported_projects = []

        for fname in targets:
            path = self.imports_dir / fname
            try:
                with path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                project = Project.from_dict(data)
                self.save_project(project)
                imported_projects.append(project)
            except Exception as error:
                raise CorruptDataError(f"Failed to import '{fname}': {error}") from error

        return imported_projects
