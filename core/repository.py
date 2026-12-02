import os

from core.branch_manager import BranchManager
from core.commit_manager import CommitManager
from core.diff_service import DiffService
from core.errors import VCSError
from core.history import History
from core.index_store import IndexStore
from core.object_store import ObjectStore
from core.ref_store import RefStore
from core.rollback_manager import RollbackManager


class Repository:
    """
    Репозиторий: знает свои пути и собирает все компоненты вместе.
    """
    DIR_NAME = ".myvcs"
    DEFAULT_BRANCH = "main"

    def __init__(self, root="."):
        """
        Args:
            root (str): корень рабочей папки проекта
        """
        self.root = root
        self.path = os.path.join(root, self.DIR_NAME)

    def exists(self):
        """Проверяет, создан ли репозиторий."""
        return os.path.isdir(self.path)

    def init(self):
        """Создаёт структуру .myvcs/ и подключает компоненты."""
        if self.exists():
            raise VCSError("Репозиторий уже инициализирован")

        os.makedirs(os.path.join(self.path, "objects"))
        os.makedirs(os.path.join(self.path, "refs", "heads"))
        with open(os.path.join(self.path, "HEAD"), "w") as f:
            f.write(f"ref: refs/heads/{self.DEFAULT_BRANCH}")
        with open(os.path.join(self.path, "index"), "w") as f:
            f.write("{}")

        self._wire()
        return self

    @classmethod
    def open(cls, root="."):
        """Открывает существующий репозиторий."""
        repo = cls(root)
        if not repo.exists():
            raise VCSError("Репозиторий не инициализирован. "
                           "Сначала выполните: python vcs.py init")
        repo._wire()
        return repo

    def _wire(self):
        """Создаёт хранилища и сервисы и связывает их между собой."""
        p = self.path
        self.objects = ObjectStore(os.path.join(p, "objects"))
        self.index = IndexStore(os.path.join(p, "index"))
        self.refs = RefStore(os.path.join(p, "refs", "heads"), os.path.join(p, "HEAD"))

        self.commits = CommitManager(self.objects, self.index, self.refs)
        self.history = History(self.objects, self.commits, self.refs)
        self.branches = BranchManager(self)
        self.rollbacks = RollbackManager(self)
        self.diffs = DiffService(self)
