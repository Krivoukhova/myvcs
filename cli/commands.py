import os

from core.diff_service import DiffService
from core.errors import VCSError
from core.repository import Repository


class Command:
    """
    Базовый класс команды CLI: описывает аргументы и
    выполняет действие. 
    """
    name = ""          # имя команды: python vcs.py <name>
    help = ""          # краткая строка в общем списке команд
    description = ""   # подробное описание для `python vcs.py <name> -h`
    epilog = ""        # примеры использования для `python vcs.py <name> -h`

    def configure(self, parser):
        """Добавляет аргументы команды в подпарсер."""

    def run(self, args):
        """Выполняет команду. Возвращает код возврата."""
        raise NotImplementedError


class InitCommand(Command):
    """Команда init: создаёт пустой репозиторий (.myvcs/) в текущей папке."""
    description = "Создаёт в текущей папке служебный каталог .myvcs/ с пустой веткой main."
    epilog = "Примеры:\n  python vcs.py init"
    name = "init"
    help = "Создать репозиторий"

    def run(self, args):
        """Создаёт репозиторий и сообщает путь к нему."""
        repo = Repository(".").init()
        print(f"Репозиторий создан в {os.path.abspath(repo.path)}")
        return 0


class AddCommand(Command):
    """Команда add: сохраняет файлы как blob и кладёт их в индекс."""
    description = "Сохраняет текущее содержимое файлов и помечает их для следующего коммита."
    epilog = "Примеры:\n  python vcs.py add main.py\n  python vcs.py add a.txt src/b.py"
    name = "add"
    help = "Добавить файлы в индекс"

    def configure(self, parser):
        """Принимает один или несколько путей к файлам."""
        parser.add_argument("files", nargs="+", help="Пути к файлам")

    def run(self, args):
        """Добавляет файлы в индекс; ненайденные перечисляет отдельно."""
        staged, missing = Repository.open().commits.add_files(args.files)
        for path in missing:
            print(f"Файл {path} не найден")
        for path, sha1 in staged:
            print(f"Добавлен: {path} (blob {sha1[:8]})")
        return 1 if missing and not staged else 0


class CommitCommand(Command):
    """Команда commit: превращает индекс в коммит на текущей ветке."""
    description = "Фиксирует содержимое индекса как новый коммит на текущей ветке. Индекс после этого очищается."
    epilog = "Примеры:\n  python vcs.py commit -m 'Первый коммит'"
    name = "commit"
    help = "Создать коммит"

    def configure(self, parser):
        parser.add_argument("-m", "--message", required=True, help="Сообщение коммита")

    def run(self, args):
        """Создаёт коммит и печатает его хеш, ветку и сообщение."""
        repo = Repository.open()
        sha1 = repo.commits.create_commit(args.message)
        print(f"Коммит {sha1[:8]} создан")
        print(f"   Ветка: {repo.refs.get_current_branch()}")
        print(f"   Сообщение: {args.message}")
        return 0


class DiffCommand(Command):
    """Команда diff: построчное сравнение двух файлов или двух коммитов."""
    description = "Сравнивает два файла или два коммита и показывает добавленные и удалённые строки."
    epilog = "Примеры:\n  python vcs.py diff old.txt new.txt\n  python vcs.py diff HEAD~1 HEAD\n  python vcs.py diff 'Первый коммит' 'Второй коммит'"
    name = "diff"
    help = "Сравнить два файла или два коммита"

    def configure(self, parser):
        parser.add_argument("target1", help="Файл 1 или коммит 1 (имя, хеш, HEAD~N)")
        parser.add_argument("target2", help="Файл 2 или коммит 2 (имя, хеш, HEAD~N)")

    def run(self, args):
        """Определяет, что сравнивать (файлы или коммиты), и печатает различия."""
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
        """Печатает строки diff в виде `<операция> строка <номер>: <текст>`."""
        for op, number, text in lines:
            print(f"  {op} строка {number}: {text}")


class InspectCommand(Command):
    """Команда inspect: таблица всех объектов хранилища."""
    description = "Показывает хеш, тип (blob, tree, commit) и размер каждого объекта хранилища."
    epilog = "Примеры:\n  python vcs.py inspect"
    name = "inspect"
    help = "Показать все объекты"

    def run(self, args):
        """Печатает таблицу: хеш, тип и размер каждого объекта."""
        print(f"{'Хеш':<45} {'Тип':<10} {'Размер':>8}")
        print("-" * 65)
        for sha1, obj_type, size in Repository.open().objects.list_objects():
            print(f"{sha1:<45} {obj_type:<10} {size:>8}")
        return 0


class LogCommand(Command):
    """Команда log: история коммитов текущей ветки."""
    description = "Показывает историю текущей ветки: сокращённый хеш и сообщение. Вершина помечена HEAD."
    epilog = "Примеры:\n  python vcs.py log"
    name = "log"
    help = "Показать историю коммитов"

    def run(self, args):
        """Печатает коммиты от новых к старым, отмечая HEAD и ORIG_HEAD."""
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
    """Команда rollback: обратимый откат HEAD (soft / hard)."""
    description = "Двигает HEAD на выбранный коммит, не удаляя историю. Вернуться можно через ORIG_HEAD."
    epilog = "Примеры:\n  python vcs.py rollback HEAD~1\n  python vcs.py rollback 'Первый коммит'\n  python vcs.py rollback a1b2c3d4 --hard\n  python vcs.py rollback ORIG_HEAD"
    name = "rollback"
    help = "Откат HEAD к версии без удаления коммитов (по умолчанию мягкий)"

    def configure(self, parser):
        parser.add_argument("commit", help="Имя коммита, хеш, HEAD~N или ORIG_HEAD")
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--soft", action="store_true",
                           help="Только переместить HEAD, файлы не трогать")
        group.add_argument("--hard", action="store_true",
                           help="Вернуть файлы к версии, изменения положить в индекс")

    def run(self, args):
        """Выполняет откат и печатает, какие файлы затронуты."""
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
    """Команда reset: необратимый сброс ветки с удалением новых коммитов."""
    description = "Ставит ветку на выбранный коммит и безвозвратно удаляет более новые коммиты текущей ветки (коммиты других веток не затрагиваются)."
    epilog = "Примеры:\n  python vcs.py reset HEAD~2\n  python vcs.py reset 'Первый коммит'"
    name = "reset"
    help = "Сбросить ветку к коммиту и УДАЛИТЬ более новые коммиты"

    def configure(self, parser):
        parser.add_argument("commit", help="Имя коммита, хеш или HEAD~N")

    def run(self, args):
        """Сбрасывает ветку и перечисляет удалённые коммиты и объекты."""
        res = Repository.open().rollbacks.reset(args.commit)
        print(f"Ветка сброшена на {res['new'][:8]}")
        for sha1 in res["deleted_commits"]:
            print(f"  удалён коммит {sha1[:8]}")
        print(f"Удалено объектов: {res['deleted_objects']}. Файлы проекта не тронуты")
        return 0


class BranchCommand(Command):
    """Команда branch: список веток, создание и удаление ветки."""
    name = "branch"
    help = "Показать, создать или удалить ветку"
    description = ("Без аргументов показывает список веток (текущая отмечена *).\n"
                   "С именем создаёт новую ветку в текущем коммите, но не переключается на неё.\n"
                   "С ключом -d удаляет ветку; ветку, на которой вы сейчас находитесь, удалить нельзя.")
    epilog = ("Примеры:\n"
              "  python vcs.py branch              список веток\n"
              "  python vcs.py branch feature      создать ветку feature\n"
              "  python vcs.py branch -d feature   удалить ветку feature")

    def configure(self, parser):
        """Имя ветки необязательно: без него команда печатает список."""
        parser.add_argument("name", nargs="?", help="Имя ветки")
        parser.add_argument("-d", "--delete", action="store_true",
                            help="Удалить ветку (нельзя удалить текущую)")

    def run(self, args):
        """Выбирает действие: список, создание или удаление."""
        repo = Repository.open()
        if args.delete:
            if not args.name:
                raise VCSError("Укажите имя ветки: branch -d <имя>")
            sha1 = repo.branches.delete(args.name)
            print(f"Ветка {args.name} удалена (была на {sha1[:8] if sha1 else 'пустой'})")
        elif args.name:
            sha1 = repo.branches.create(args.name)
            print(f"Ветка {args.name} создана на коммите {sha1[:8]}")
        else:
            for name, is_current in repo.branches.list():
                print(f"{'*' if is_current else ' '} {name}")
        return 0


class CheckoutCommand(Command):
    """Команда checkout: переключение на ветку (с -b — сначала создание)."""
    name = "checkout"
    help = "Переключиться на ветку"
    description = ("Переключает HEAD на ветку и приводит файлы проекта к её версии.\n"
                   "Не работает, если в индексе есть незакоммиченные файлы или переключение "
                   "затёрло бы ваши правки.\n"
                   "С ключом -b ветка сначала создаётся из текущего коммита.")
    epilog = ("Примеры:\n"
              "  python vcs.py checkout feature      перейти на feature\n"
              "  python vcs.py checkout -b feature   создать feature и перейти на неё")

    def configure(self, parser):
        """Принимает имя ветки и флаг -b."""
        parser.add_argument("name", help="Имя ветки")
        parser.add_argument("-b", action="store_true", dest="create",
                            help="Создать ветку и сразу переключиться")

    def run(self, args):
        """Создаёт ветку при -b, затем переключается и печатает итог."""
        repo = Repository.open()
        if args.create:
            repo.branches.create(args.name)
        try:
            res = repo.branches.switch(args.name)
        except VCSError:
            if args.create:                       # не оставляем «лишнюю» ветку
                repo.refs.delete_branch(args.name)
            raise
        print(f"Переключено на ветку {args.name}")
        for path in res["changed"]:
            print(f"  обновлён: {path}")
        for path in res["removed"]:
            print(f"  удалён: {path}")
        return 0


ALL_COMMANDS = [InitCommand(), AddCommand(), CommitCommand(), DiffCommand(),
                InspectCommand(), LogCommand(), RollbackCommand(), ResetCommand(),
                BranchCommand(), CheckoutCommand()]
