import os
import time

class CommitManager:
    """
    Создание коммитов и деревьев (tree).
    """
    def __init__(self, objects, index, refs):
        """
        Создаёт менеджер коммитов.
        Args:
            objects (ObjectStore): хранилище объектов
            index (IndexStore): индекс
            refs (RefStore): ссылки (ветки, HEAD)
        Returns:
            None
        """
        self.objects = objects
        self.index = index
        self.refs = refs

    def create_tree(self, entries):
        """
        Собирает tree из словаря {путь: хеш}.
        Args:
            entries (dict): {"main.py": "a1b2c3...", ...}
        Returns:
            str: хеш созданного tree
        """
        lines = []
        for path, sha1 in sorted(entries.items()):
            lines.append(f"100644 {path}\0{sha1}")

        data = "\n".join(lines).encode("utf-8")
        return self.objects.save("tree", data)

    def create_commit(self, message):
        """
        Создаёт коммит из текущего индекса.
        Args:
            message (str): сообщение коммита
        Returns:
            str: хеш созданного коммита
        """
        if message is None or message.strip() == "":
            raise ValueError("Сообщение коммита не может быть пустым")

        entries = self.index.get_files()

        if not entries:
            raise ValueError("Индекс пуст. Нечего коммитить")

        tree_sha1 = self.create_tree(entries)
        parent_sha1 = self.refs.get_branch_commit("main")

        timestamp = int(time.time())
        author = "Student <student@mail.ru>"

        lines = [
            f"tree {tree_sha1}",
        ]
        if parent_sha1:
            lines.append(f"parent {parent_sha1}")
        lines.append(f"author {author} {timestamp}")
        lines.append(f"committer {author} {timestamp}")
        lines.append("")
        lines.append(message)

        data = "\n".join(lines).encode("utf-8")
        commit_sha1 = self.objects.save("commit", data)

        self.refs.update_branch("main", commit_sha1)
        self.index.clear()

        return commit_sha1

    def load_commit(self, commit_sha1):
        """
        Загружает коммит по хешу и разбирает его поля.
        Args:
            commit_sha1 (str): хеш коммита
        Returns:
            dict: {"tree": ..., "parent": ..., "message": ...}
        """
        obj_type, data = self.objects.load(commit_sha1)

        if obj_type != "commit":
            raise ValueError(f"Объект {commit_sha1} не является коммитом")

        text = data.decode("utf-8")
        lines = text.split("\n")

        result = {"tree": None, "parent": None, "message": ""}

        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith("tree "):
                result["tree"] = line[5:].strip()
            elif line.startswith("parent "):
                result["parent"] = line[7:].strip()
            elif line == "":
                result["message"] = "\n".join(lines[i + 1:])
                break
            i += 1

        return result

    def read_tree(self, tree_sha1):
        """
        Читает tree и возвращает словарь {путь: хеш_blob}.
        Args:
            tree_sha1 (str): хеш tree
        Returns:
            dict: {"main.py": "5e9bb178...", ...}
        """
        obj_type, data = self.objects.load(tree_sha1)

        if obj_type != "tree":
            raise ValueError(f"Объект {tree_sha1} не является tree")

        result = {}
        text = data.decode("utf-8")

        for line in text.split("\n"):
            if not line.strip():
                continue
            if "\0" in line:
                left, sha1 = line.split("\0", 1)
                parts = left.split(" ", 1)
                path = parts[1]
                result[path] = sha1

        return result

    def read_blob(self, blob_sha1):
        """
        Читает blob и возвращает список строк.
        Args:
            blob_sha1 (str): хеш blob
        Returns:
            list[str]: строки файла
        """
        obj_type, data = self.objects.load(blob_sha1)

        if obj_type != "blob":
            raise ValueError(f"Объект {blob_sha1} не является blob")

        text = data.decode("utf-8")
        return [line for line in text.split("\n") if line.strip() != ""]

    def inspect_all(self):
        """
        Проходит по всем объектам в objects/ и определяет их тип.
        Returns:
            list[dict]: список {"sha1": ..., "type": ...}
        """
        result = []
        objects_dir = self.objects.objects_dir

        for folder in sorted(os.listdir(objects_dir)):
            folder_path = os.path.join(objects_dir, folder)
            if not os.path.isdir(folder_path):
                continue

            for filename in sorted(os.listdir(folder_path)):
                sha1 = folder + filename
                try:
                    obj_type, data = self.objects.load(sha1)
                    result.append({
                        "sha1": sha1,
                        "type": obj_type,
                        "size": len(data),
                    })
                except Exception:
                    result.append({
                        "sha1": sha1,
                        "type": "unknown",
                        "size": 0,
                    })

        return result