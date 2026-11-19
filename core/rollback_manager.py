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
            for path in changed:
                full = os.path.join(repo.root, path)
                os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
                with open(full, "wb") as f:
                    f.write(repo.objects.load(new_tree[path])[1])
            for path in removed:
                if os.path.exists(os.path.join(repo.root, path)):
                    os.remove(os.path.join(repo.root, path))
            repo.index.clear()
            for path in changed:
                repo.index.add(path, new_tree[path])

        if new != old:
            repo.refs.set_orig_head(old)
            repo.refs.update_branch(repo.refs.get_current_branch(), new)
        return {"old": old, "new": new, "changed": changed, "removed": removed}

    def reset(self, ref):
        """
        Ставит ветку на коммит ref и удаляет все более новые коммиты и
        объекты, нужные только им. Файлы не меняются, индекс очищается.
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

        repo.refs.update_branch(repo.refs.get_current_branch(), target)
        repo.refs.set_orig_head(None)
        repo.index.clear()

        deleted = sum(1 for sha1 in objects if repo.objects.delete(sha1))
        return {"new": target, "deleted_commits": commits, "deleted_objects": deleted}
