import re

from core.errors import VCSError


class History:
    """
    Навигация по истории: разбор ссылок (имя коммита, HEAD, HEAD~N, ORIG_HEAD, хеш),
    обход цепочки родителей, сбор объектов коммита.
    """
    def __init__(self, objects, commits, refs):
        """
        Args:
            objects (ObjectStore): хранилище объектов
            commits (CommitManager): чтение коммитов
            refs (RefStore): ветки и HEAD
        """
        self.objects = objects
        self.commits = commits
        self.refs = refs

    def head(self):
        """Возвращает хеш вершины текущей ветки или None, если коммитов нет."""
        return self.refs.get_branch_commit(self.refs.get_current_branch())

    def resolve(self, ref):
        """
        Превращает ссылку в полный хеш коммита.
        Коммит можно указать по имени (сообщению коммита), хешу или спец-ссылке.
        Примеры: "Первый коммит", HEAD, HEAD~2, ORIG_HEAD, a1b2c3d4 (от 4 символов),
        a1b2~1, "Первый коммит"~1.
        """
        ref = (ref or "").strip()
        match = re.match(r"^(.*)~(\d*)$", ref)
        base, steps = (match.group(1), match.group(2)) if match else (ref, "")

        sha1 = self._find(base or "HEAD")
        for _ in range(int(steps or 1) if match else 0):
            sha1 = self.commits.load_commit(sha1).parent
            if sha1 is None:
                raise VCSError("У коммита нет предка (слишком большое N)")
        return sha1

    def _find(self, name):
        """Находит коммит по HEAD, ORIG_HEAD, началу хеша или имени (сообщению)."""
        if name in ("HEAD", "ORIG_HEAD"):
            sha1 = self.head() if name == "HEAD" else self.refs.get_orig_head()
            if sha1 is None:
                raise VCSError(f"{name} не задан")
            return sha1

        if len(name) >= 4:
            found = [h for h in self.objects.find_by_prefix(name)
                     if self.objects.load(h)[0] == "commit"]
            if len(found) == 1:
                return found[0]

        return self._find_by_message(name)

    def _find_by_message(self, message):
        """
        Ищет коммит по имени (тексту сообщения). Сначала в истории текущей
        ветки, затем в остальных ветках и по ORIG_HEAD.
        Raises:
            VCSError: коммит не найден или таких коммитов несколько
        """
        current = self.head()
        scopes = [[current] if current else [],
                  [self.refs.get_orig_head()] +
                  [self.refs.get_branch_commit(b) for b in self.refs.list_branches()]]
        for tips in scopes:
            seen = []
            for tip in tips:
                if not tip or not self.objects.exists(tip):
                    continue
                for sha1 in self.walk(tip):
                    if sha1 not in seen and self.commits.load_commit(sha1).message.strip() == message:
                        seen.append(sha1)
            if len(seen) == 1:
                return seen[0]
            if len(seen) > 1:
                hashes = ", ".join(h[:8] for h in seen)
                raise VCSError(f"Несколько коммитов с именем {message!r}: {hashes}. "
                               "Укажите хеш")
        raise VCSError(f"Коммит {message!r} не найден (имя или хеш)")

    def walk(self, start_sha1):
        """Возвращает хеши коммитов от start_sha1 к первому (новые идут первыми)."""
        chain = []
        sha1 = start_sha1
        while sha1:
            chain.append(sha1)
            sha1 = self.commits.load_commit(sha1).parent
        return chain

    def collect_objects(self, commit_sha1):
        """Возвращает хеши всех коммитов, tree и blob, достижимых из коммита."""
        result = set()
        for sha1 in self.walk(commit_sha1):
            tree = self.commits.load_commit(sha1).tree
            result |= {sha1, tree, *self.commits.read_tree(tree).values()}
        return result
