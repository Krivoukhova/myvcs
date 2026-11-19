from dataclasses import dataclass, field


@dataclass(frozen=True)
class Commit:
    """
    Разобранный коммит.
    """
    sha1: str
    tree: str
    parent: str
    author: str
    message: str


@dataclass(frozen=True)
class ObjectInfo:
    """
    Краткая информация об объекте в хранилище.
    """
    sha1: str
    type: str
    size: int


@dataclass
class StageResult:
    """
    Итог добавления файлов в индекс.
    """
    staged: list = field(default_factory=list)   # [(путь, sha1 blob)]
    missing: list = field(default_factory=list)  # [путь, ...]


@dataclass
class FileDiff:
    """
    Изменения одного файла. status: "added", "removed", "modified"
    или "binary" (содержимое не текст, построчное сравнение невозможно).
    """
    path: str
    status: str
    added: tuple = ()
    removed: tuple = ()


@dataclass
class RollbackResult:
    """
    Итог отката (rollback).
    """
    old: str
    new: str
    mode: str
    changed: list = field(default_factory=list)
    removed: list = field(default_factory=list)


@dataclass
class ResetResult:
    """
    Итог сброса (reset).
    """
    new: str
    deleted_commits: list = field(default_factory=list)
    deleted_objects: int = 0
