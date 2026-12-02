import os

from core.errors import VCSError


class RollbackManager:
    """
    Откат (rollback) и сброс (reset).
    """
    def __init__(self, repo):
        """
        Args:
            repo (Repository): репозиторий, с чьими хранилищами работаем
        """
        self.repo = repo

    def rollback(self, ref, mode="soft"):
        """
        Двигает HEAD на коммит ref, не удаляя коммиты. Прежняя вершина
        запоминается в ORIG_HEAD, поэтому откат можно отменить.
        soft: файлы и индекс не трогаются.
        hard: файлы приводятся к версии коммита (лишние удаляются),
              изменившиеся файлы попадают в индекс.
        Returns:
            dict: old, new, changed (список файлов), removed (список файлов)
        """
        if mode not in ("soft", "hard"):
            raise VCSError("Режим отката должен быть soft или hard")
        repo = self.repo

        old = repo.history.head()
        if old is None:
            raise VCSError("В репозитории ещё нет коммитов")
        new = repo.history.resolve(ref)

        old_tree = repo.commits.tree_of(old)
        new_tree = repo.commits.tree_of(new)
        changed = sorted(p for p in new_tree if old_tree.get(p) != new_tree[p])
        removed = sorted(p for p in old_tree if p not in new_tree)

        if mode == "hard":
            self.restore_files(old_tree, new_tree)
            repo.index.clear()
            for path in changed:
                repo.index.add(path, new_tree[path])

        if new != old:
            repo.refs.set_orig_head(old)
            repo.refs.update_branch(repo.refs.get_current_branch(), new)
        return {"old": old, "new": new, "changed": changed, "removed": removed}

    def restore_files(self, old_tree, new_tree):
        """
        Приводит файлы проекта от версии old_tree к версии new_tree: изменившиеся
        записывает из хранилища, лишние удаляет. HEAD и индекс не трогает.
        Используется и жёстким откатом, и переключением веток (checkout).
        Args:
            old_tree (dict): {путь: хеш blob} текущей версии
            new_tree (dict): {путь: хеш blob} целевой версии
        Returns:
            tuple: (changed, removed) — списки записанных и удалённых файлов
        """
        repo = self.repo
        changed = sorted(p for p in new_tree if old_tree.get(p) != new_tree[p])
        removed = sorted(p for p in old_tree if p not in new_tree)
        for path in changed:
            full = os.path.join(repo.root, path)
            os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
            with open(full, "wb") as f:
                f.write(repo.objects.load(new_tree[path])[1])
        for path in removed:
            full = os.path.join(repo.root, path)
            if os.path.exists(full):
                os.remove(full)
        return changed, removed

    def reset(self, ref):
        """
        Ставит ветку на коммит ref и удаляет все более новые коммиты и
        объекты, нужные только им. Коммиты, достижимые из других веток,
        не удаляются. Файлы не меняются, индекс очищается.
        Returns:
            dict: new, deleted_commits (список), deleted_objects (число)
        """
        repo, history = self.repo, self.repo.history

        head = history.head()
        if head is None:
            raise VCSError("В репозитории ещё нет коммитов")
        target = history.resolve(ref)
        if target not in history.walk(head):
            raise VCSError("Коммит не входит в историю текущей ветки")

        starts = [head]
        orig = repo.refs.get_orig_head()
        if orig and repo.objects.exists(orig):
            starts.append(orig)

        kept = set(history.walk(target))
        commits, objects = [], set()
        for start in starts:
            commits += [c for c in history.walk(start) if c not in kept and c not in commits]
            objects |= history.collect_objects(start)
        objects -= history.collect_objects(target)

        # коммиты и объекты других веток удалять нельзя
        current = repo.refs.get_current_branch()
        for name in repo.refs.list_branches():
            tip = repo.refs.get_branch_commit(name) if name != current else None
            if tip and repo.objects.exists(tip):
                protected = history.collect_objects(tip)
                objects -= protected
                commits = [c for c in commits if c not in protected]

        repo.refs.update_branch(repo.refs.get_current_branch(), target)
        repo.refs.set_orig_head(None)
        repo.index.clear()

        deleted = sum(1 for sha1 in objects if repo.objects.delete(sha1))
        return {"new": target, "deleted_commits": commits, "deleted_objects": deleted}
