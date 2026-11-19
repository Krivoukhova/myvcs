import os
import time
from collections import namedtuple

from core.errors import VCSError
from utils.file_io import FileIO

Commit = namedtuple("Commit", "sha1 tree parent author message")


class CommitManager:
    """
    Добавление файлов в индекс, создание и чтение blob, tree и commit.
    """
    AUTHOR = "Student <student@mail.ru>"

    def __init__(self, objects, index, refs):
        """
        Args:
            objects (ObjectStore): хранилище объектов
            index (IndexStore): индекс
            refs (RefStore): ветки и HEAD
        """
        self.objects = objects
        self.index = index
        self.refs = refs

    def add_files(self, paths, workdir="."):
        """
        Сохраняет файлы как blob и записывает их в индекс.
        Returns:
            tuple: ([(путь, хеш)] добавленные, [путь] не найденные)
        """
        staged, missing = [], []
        for path in paths:
            full = os.path.join(workdir, path)
            if not os.path.isfile(full):
                missing.append(path)
                continue
            with open(full, "rb") as f:
                sha1 = self.objects.save("blob", f.read())
            self.index.add(path, sha1)
            staged.append((path, sha1))
        return staged, missing

    def create_tree(self, entries):
        """
        Собирает tree из словаря {путь: хеш}.
        Returns:
            str: хеш tree
        """
        lines = [f"100644 {p}\0{h}" for p, h in sorted(entries.items())]
        return self.objects.save("tree", "\n".join(lines).encode("utf-8"))

    def create_commit(self, message):
        """
        Создаёт коммит из индекса и двигает текущую ветку.
        Returns:
            str: хеш коммита
        """
        if message is None or message.strip() == "":
            raise VCSError("Сообщение коммита не может быть пустым")
        entries = self.index.get_files()
        if not entries:
            raise VCSError("Индекс пуст. Нечего коммитить")

        branch = self.refs.get_current_branch()
        parent = self.refs.get_branch_commit(branch)
        stamp = int(time.time())

        lines = [f"tree {self.create_tree(entries)}"]
        if parent:
            lines.append(f"parent {parent}")
        lines += [f"author {self.AUTHOR} {stamp}",
                  f"committer {self.AUTHOR} {stamp}", "", message]

        sha1 = self.objects.save("commit", "\n".join(lines).encode("utf-8"))
        self.refs.update_branch(branch, sha1)
        self.index.clear()
        return sha1

    def load_commit(self, sha1):
        """
        Читает коммит.
        Returns:
            Commit: (sha1, tree, parent, author, message)
        """
        obj_type, data = self.objects.load(sha1)
        if obj_type != "commit":
            raise VCSError(f"Объект {sha1} не является коммитом")

        head, _, message = data.decode("utf-8").partition("\n\n")
        fields = {}
        for line in head.split("\n"):
            key, _, value = line.partition(" ")
            fields[key] = value.strip()
        return Commit(sha1, fields.get("tree"), fields.get("parent"),
                      fields.get("author"), message)

    def read_tree(self, tree_sha1):
        """
        Читает tree.
        Returns:
            dict: {путь: хеш blob}
        """
        obj_type, data = self.objects.load(tree_sha1)
        if obj_type != "tree":
            raise VCSError(f"Объект {tree_sha1} не является tree")

        result = {}
        for line in data.decode("utf-8").split("\n"):
            if "\0" in line:
                left, sha1 = line.split("\0", 1)
                result[left.split(" ", 1)[1]] = sha1
        return result

    def tree_of(self, commit_sha1):
        """Возвращает {путь: хеш blob} для коммита."""
        return self.read_tree(self.load_commit(commit_sha1).tree)

    def read_blob(self, blob_sha1):
        """
        Читает blob.
        Returns:
            list[str]: непустые строки файла
        """
        obj_type, data = self.objects.load(blob_sha1)
        if obj_type != "blob":
            raise VCSError(f"Объект {blob_sha1} не является blob")
        return FileIO.split_lines(FileIO.decode(data))
