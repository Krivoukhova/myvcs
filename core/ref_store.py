import os

class RefStore:
    """
    Управление ветками и указателем HEAD.
    """
    def __init__(self, refs_dir, head_file):
        """
        Создаёт хранилище ссылок.
        Args:
            refs_dir (str): путь к папке refs/heads/
            head_file (str): путь к файлу HEAD
        Returns:
            None
        """
        if refs_dir is None:
            raise ValueError("Путь к refs не может быть None")
        if head_file is None:
            raise ValueError("Путь к HEAD не может быть None")

        self.refs_dir = refs_dir
        self.head_file = head_file

    def get_current_branch(self):
        """
        Возвращает имя текущей ветки.
        Returns:
            str: имя ветки (например, "main")
        """
        with open(self.head_file, "r", encoding="utf-8") as f:
            content = f.read().strip()

        if content.startswith("ref: refs/heads/"):
            return content[len("ref: refs/heads/"):]
        return content

    def get_branch_commit(self, branch):
        """
        Возвращает хеш последнего коммита в ветке.
        Args:
            branch (str): имя ветки
        Returns:
            str: хеш коммита или None, если ветка пуста
        """
        branch_file = os.path.join(self.refs_dir, branch)

        if not os.path.exists(branch_file):
            return None

        with open(branch_file, "r", encoding="utf-8") as f:
            return f.read().strip()

    def update_branch(self, branch, commit_sha1):
        """
        Обновляет хеш коммита в ветке.
        Args:
            branch (str): имя ветки
            commit_sha1 (str): хеш коммита
        Returns:
            None
        """
        if commit_sha1 is None:
            raise ValueError("Хеш коммита не может быть None")

        branch_file = os.path.join(self.refs_dir, branch)
        with open(branch_file, "w", encoding="utf-8") as f:
            f.write(commit_sha1)

    def get_orig_head(self):
        """Возвращает хеш вершины до последнего отката или None."""
        path = os.path.join(os.path.dirname(self.head_file), "ORIG_HEAD")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()

    def set_orig_head(self, sha1):
        """Запоминает вершину перед откатом."""
        path = os.path.join(os.path.dirname(self.head_file), "ORIG_HEAD")
        if sha1 is None:
            if os.path.exists(path):
                os.remove(path)
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(sha1)


    def list_branches(self):
        """
        Возвращает имена всех веток по алфавиту.
        Текущая ветка включается всегда, даже если в ней ещё нет коммитов
        (файл ветки появляется только после первого коммита).
        Returns:
            list[str]: имена веток
        """
        names = set()
        if os.path.isdir(self.refs_dir):
            names = {n for n in os.listdir(self.refs_dir)
                     if os.path.isfile(os.path.join(self.refs_dir, n))}
        names.add(self.get_current_branch())
        return sorted(names)

    def branch_exists(self, branch):
        """
        Проверяет, существует ли ветка.
        Args:
            branch (str): имя ветки
        Returns:
            bool: True, если ветка существует
        """
        return branch in self.list_branches()

    def create_branch(self, branch, commit_sha1):
        """
        Создаёт ветку, указывающую на коммит. Проверок не делает —
        их выполняет BranchManager.
        Args:
            branch (str): имя новой ветки
            commit_sha1 (str): хеш коммита, с которого стартует ветка
        Returns:
            None
        """
        self.update_branch(branch, commit_sha1)

    def delete_branch(self, branch):
        """
        Удаляет файл ветки. Сами коммиты и объекты остаются в хранилище.
        Args:
            branch (str): имя ветки
        Returns:
            None
        """
        path = os.path.join(self.refs_dir, branch)
        if os.path.exists(path):
            os.remove(path)

    def set_current_branch(self, branch):
        """
        Переключает HEAD на ветку (только записывает HEAD, файлы проекта
        не трогает).
        Args:
            branch (str): имя ветки
        Returns:
            None
        """
        with open(self.head_file, "w", encoding="utf-8") as f:
            f.write(f"ref: refs/heads/{branch}")
