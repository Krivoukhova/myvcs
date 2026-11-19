from diff.diff_manager import DiffManager
from utils.file_io import FileIO


class DiffService:
    """
    Сравнение файлов и коммитов. Возвращает данные, ничего не печатает.
    """
    def __init__(self, repo=None):
        """
        Args:
            repo (Repository): нужен только для diff_commits
        """
        self.repo = repo

    @staticmethod
    def _compare(old, new):
        """Возвращает список изменений [(операция, номер строки, текст)]."""
        diff = DiffManager()
        diff.compare(old, new)
        return list(diff.adder.to_tuple() + diff.remover.to_tuple())

    @classmethod
    def diff_files(cls, path1, path2):
        """Сравнивает два файла. Возвращает [(операция, номер строки, текст)]."""
        io = FileIO()
        return cls._compare(io.read_lines(path1), io.read_lines(path2))

    def diff_commits(self, ref1, ref2):
        """
        Сравнивает два коммита.
        Returns:
            list: [(путь, статус, изменения)], статус: added, removed, modified
        """
        commits, history = self.repo.commits, self.repo.history
        tree1 = commits.tree_of(history.resolve(ref1))
        tree2 = commits.tree_of(history.resolve(ref2))

        result = []
        for path in sorted(set(tree1) | set(tree2)):
            if path not in tree1:
                result.append((path, "added", []))
            elif path not in tree2:
                result.append((path, "removed", []))
            elif tree1[path] != tree2[path]:
                lines = self._compare(commits.read_blob(tree1[path]),
                                      commits.read_blob(tree2[path]))
                result.append((path, "modified", lines))
        return result
