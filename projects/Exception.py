class KPBException(Exception):
    """Base class for all KaPyBoard domain exceptions."""


class ValidationError(KPBException):
    """Raised when an entity attribute fails validation (empty or too long)."""


class InvalidBoardStateError(KPBException):
    """Raised when a board operation violates business rules (e.g. board limits)."""


class PersistenceError(KPBException):
    """Base exception for file I/O and serialization errors."""


class ProjectNotFoundError(PersistenceError):
    """Raised when attempting to load a project file that does not exist."""


class CorruptDataError(PersistenceError):
    """Raised when a save file contains invalid JSON or corrupted schema."""
