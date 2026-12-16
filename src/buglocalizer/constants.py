from enum import StrEnum

class ChangeType(StrEnum):
    ADDED = "added"
    REMOVED = "removed"

class SourceVersion(StrEnum):
    PARENT = "parent"
    BIC = "bic"