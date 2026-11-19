import os

from core.diff_service import DiffService
from core.errors import VCSError
from core.repository import Repository


class Command:
    """
    Базовый класс команды CLI: описывает аргументы и
    выполняет действие. 
    """
    name = ""
    help = ""

    def configure(self, parser):
        """Добавляет аргументы команды в подпарсер."""

    def run(self, args):
        """Выполняет команду. Возвращает код возврата."""
        raise NotImplementedError


class InitCommand(Command):
    name = "init"
    help = "Создать репозиторий"

    def run(self, args):
        repo = Repository(".").init()
        print(f"Репозиторий создан в {os.path.abspath(repo.path)}")
        return 0


class AddCommand(Command):
    name = "add"
    help = "Добавить файлы в индекс"

    def configure(self, parser):
        parser.add_argument("files", nargs="+", help="Пути к файлам")

    def run(self, args):
        staged, missing = Repository.open().commits.add_files(args.files)
        for path in missing:
            print(f"Файл {path} не найден")
        for path, sha1 in staged:
            print(f"Добавлен: {path} (blob {sha1[:8]})")
        return 1 if missing and not staged else 0


class CommitCommand(Command):
    name = "commit"
    help = "Создать коммит"

    def configure(self, parser):
        parser.add_argument("-m", "--message", required=True, help="Сообщение коммита")

    def run(self, args):
        repo = Repository.open()
        sha1 = repo.commits.create_commit(args.message)
        print(f"Коммит {sha1[:8]} создан")
        print(f"   Ветка: {repo.refs.get_current_branch()}")
        print(f"   Сообщение: {args.message}")
        return 0


class DiffCommand(Command):
    name = "diff"
    help = "Сравнить два файла или два коммита"

    def configure(self, parser):
        parser.add_argument("target1", help="Файл 1 или коммит 1 (хеш, HEAD~N)")
        parser.add_argument("target2", help="Файл 2 или коммит 2")

    def run(self, args):
        is_file1 = os.path.isfile(args.target1)
        is_file2 = os.path.isfile(args.target2)
        if is_file1 != is_file2:
            raise VCSError(f"Файл {args.target2 if is_file1 else args.target1} не найден")

        if is_file1:
            print(f"Изменения между {args.target1} и {args.target2}:")
            self._print_lines(DiffService.diff_files(args.target1, args.target2))
            return 0

        for path, status, lines in Repository.open().diffs.diff_commits(
                args.target1, args.target2):
            sign = {"added": "+ Файл добавлен", "removed": "- Файл удалён",
                    "modified": "~ Файл изменён"}[status]
            print(f"{sign}: {path}")
            self._print_lines(lines)
        return 0

    @staticmethod
    def _print_lines(lines):
        for op, number, text in lines:
            print(f"  {op} строка {number}: {text}")


class InspectCommand(Command):
    name = "inspect"
    help = "Показать все объекты"

    def run(self, args):
        print(f"{'Хеш':<45} {'Тип':<10} {'Размер':>8}")
        print("-" * 65)
        for sha1, obj_type, size in Repository.open().objects.list_objects():
            print(f"{sha1:<45} {obj_type:<10} {size:>8}")
        return 0


class LogCommand(Command):
    name = "log"
    help = "Показать историю коммитов"

    def run(self, args):
        repo = Repository.open()
        head = repo.history.head()
        if head is None:
            print("Коммитов пока нет")
            return 0

        orig = repo.refs.get_orig_head()
        for sha1 in repo.history.walk(head):
            marks = [m for m, h in (("HEAD", head), ("ORIG_HEAD", orig)) if h == sha1]
            suffix = f" ({', '.join(marks)})" if marks else ""
            print(f"{sha1[:8]}{suffix}  {repo.commits.load_commit(sha1).message.strip()}")
        return 0


class RollbackCommand(Command):
    name = "rollback"
    help = "Откат HEAD к версии без удаления коммитов (по умолчанию мягкий)"

    def configure(self, parser):
        parser.add_argument("commit", help="Хеш, HEAD~N или ORIG_HEAD")
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--soft", action="store_true",
                           help="Только переместить HEAD, файлы не трогать")
        group.add_argument("--hard", action="store_true",
                           help="Вернуть файлы к версии, изменения положить в индекс")

    def run(self, args):
        res = Repository.open().rollbacks.rollback(
            args.commit, "hard" if args.hard else "soft")

        print(f"Выполнен {'жёсткий' if args.hard else 'мягкий'} откат: "
              f"{res['old'][:8]} -> {res['new'][:8]}")
        print("Коммиты не удалены. Вернуться: python vcs.py rollback ORIG_HEAD")
        if args.hard:
            for path in res["changed"]:
                print(f"  восстановлен: {path} (добавлен в индекс)")
            for path in res["removed"]:
                print(f"  удалён: {path}")
        else:
            print("Файлы проекта и индекс не изменены")
        return 0


class ResetCommand(Command):
    name = "reset"
    help = "Сбросить ветку к коммиту и УДАЛИТЬ более новые коммиты"

    def configure(self, parser):
        parser.add_argument("commit", help="Хеш или HEAD~N")

    def run(self, args):
        res = Repository.open().rollbacks.reset(args.commit)
        print(f"Ветка сброшена на {res['new'][:8]}")
        for sha1 in res["deleted_commits"]:
            print(f"  удалён коммит {sha1[:8]}")
        print(f"Удалено объектов: {res['deleted_objects']}. Файлы проекта не тронуты")
        return 0


ALL_COMMANDS = [InitCommand(), AddCommand(), CommitCommand(), DiffCommand(),
                InspectCommand(), LogCommand(), RollbackCommand(), ResetCommand()]
