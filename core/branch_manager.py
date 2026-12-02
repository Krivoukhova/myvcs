import os
import re

from core.errors import VCSError


class BranchManager:
    """
    Создание, удаление, список и переключение веток.

    Правила (как в git):
      * ветку, на которой находится HEAD, удалить нельзя — сначала нужно
        переключиться на другую;
      * переключаться можно только при пустом индексе и без локальных
        правок, которые переключение затёрло бы.
    """
    RESERVED = {"HEAD", "ORIG_HEAD"}
    NAME_RE = re.compile(r"^[\w][\w.\-]*$", re.UNICODE)

    def __init__(self, repo):
        """
        Args:
            repo (Repository): репозиторий, с чьими хранилищами работаем
        """
        self.repo = repo

    @classmethod
    def validate_name(cls, name):
        """
        Проверяет имя ветки: буквы, цифры, '_', '-', '.'; без пробелов и '/',
        не начинается с '-' или '.', не равно HEAD / ORIG_HEAD.
        Raises:
            VCSError: если имя недопустимо
        """
        if (not name or name in cls.RESERVED or ".." in name
                or name.endswith(".") or not cls.NAME_RE.match(name)):
            raise VCSError(f"Недопустимое имя ветки: {name!r}. Разрешены буквы, "
                           "цифры, '_', '-', '.', без пробелов и '/'")

    def list(self):
        """
        Returns:
            list[tuple]: [(имя, является_текущей)] по алфавиту
        """
        refs = self.repo.refs
        current = refs.get_current_branch()
        return [(name, name == current) for name in refs.list_branches()]

    def create(self, name):
        """
        Создаёт ветку в текущем коммите. Переключения не происходит.
        Returns:
            str: хеш коммита, на который указывает новая ветка
        Raises:
            VCSError: имя недопустимо, ветка уже есть или нет коммитов
        """
        self.validate_name(name)
        repo = self.repo
        if repo.refs.branch_exists(name):
            raise VCSError(f"Ветка {name} уже существует")
        head = repo.history.head()
        if head is None:
            raise VCSError("Нельзя создать ветку: в репозитории ещё нет коммитов")
        repo.refs.create_branch(name, head)
        return head

    def delete(self, name):
        """
        Удаляет ветку. Текущую ветку удалять нельзя.
        Returns:
            str: хеш, на который указывала ветка (чтобы её можно было вернуть)
        Raises:
            VCSError: ветки нет или она сейчас активна
        """
        refs = self.repo.refs
        if not refs.branch_exists(name):
            raise VCSError(f"Ветка {name} не найдена")
        if name == refs.get_current_branch():
            raise VCSError(f"Нельзя удалить ветку {name}: вы сейчас на ней. "
                           f"Сначала переключитесь: python vcs.py checkout <другая ветка>")
        sha1 = refs.get_branch_commit(name)
        refs.delete_branch(name)
        return sha1

    def switch(self, name):
        """
        Переключает HEAD на ветку и приводит файлы проекта к её версии через
        RollbackManager.restore_files (та же логика, что у rollback --hard):
        файлы, которых нет в новой ветке, удаляются, остальные перезаписываются.
        Returns:
            dict: changed (записанные файлы), removed (удалённые файлы)
        Raises:
            VCSError: ветки нет, индекс не пуст или есть локальные правки,
                      которые переключение затёрло бы
        """
        repo = self.repo
        refs = repo.refs
        if not refs.branch_exists(name):
            raise VCSError(f"Ветка {name} не найдена")
        if name == refs.get_current_branch():
            raise VCSError(f"Вы уже на ветке {name}")
        if repo.index.get_files():
            raise VCSError("В индексе есть файлы, не вошедшие в коммит. "
                           "Сделайте commit перед переключением")

        old_head = repo.history.head()
        new_head = refs.get_branch_commit(name)
        old_tree = repo.commits.tree_of(old_head) if old_head else {}
        new_tree = repo.commits.tree_of(new_head) if new_head else {}

        changed = sorted(p for p in new_tree if old_tree.get(p) != new_tree[p])
        removed = sorted(p for p in old_tree if p not in new_tree)
        self._check_no_conflicts(changed + removed, old_tree)

        repo.rollbacks.restore_files(old_tree, new_tree)

        refs.set_current_branch(name)
        return {"changed": changed, "removed": removed}

    def _check_no_conflicts(self, paths, old_tree):
        """
        Убеждается, что переключение не затрёт чужую работу: файл из paths
        либо отсутствует, либо в точности совпадает с версией старой ветки.
        Raises:
            VCSError: со списком конфликтующих файлов
        """
        repo = self.repo
        conflicts = []
        for path in paths:
            full = os.path.join(repo.root, path)
            if not os.path.isfile(full):
                continue
            if path not in old_tree:
                conflicts.append(path)
                continue
            with open(full, "rb") as f:
                if f.read() != repo.objects.load(old_tree[path])[1]:
                    conflicts.append(path)
        if conflicts:
            raise VCSError("Переключение затрёт локальные изменения в файлах: "
                           + ", ".join(conflicts)
                           + ". Закоммитьте их или верните прежнее содержимое")
