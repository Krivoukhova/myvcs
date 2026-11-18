import argparse
import os
import time

from utils.file_io import FileIO
from diff.diff_manager import DiffManager
from core.object_store import ObjectStore
from core.index_store import IndexStore
from core.ref_store import RefStore
from core.commit_manager import CommitManager


class VCS:
    """
    Класс CLI-интерфейса системы управления версиями.
    """
    def __init__(self):
        """
        Создаёт объект VCS.
        Returns:
            None
        """
        self.file_io = FileIO()

    def cmd_init(self):
        """
        Создаёт структуру репозитория .myvcs/.
        Returns:
            None
        """
        myvcs_dir = ".myvcs"

        if os.path.exists(myvcs_dir):
            print("Репозиторий уже инициализирован")
            return

        os.makedirs(os.path.join(myvcs_dir, "objects"))
        os.makedirs(os.path.join(myvcs_dir, "refs", "heads"))

        with open(os.path.join(myvcs_dir, "HEAD"), "w") as f:
            f.write("ref: refs/heads/main")

        with open(os.path.join(myvcs_dir, "index"), "w") as f:
            f.write("{}")

        print(f"Репозиторий создан в {os.path.abspath(myvcs_dir)}")

    def cmd_add(self, files):
        """
        Добавляет файлы в индекс.
        Args:
            files (list[str]): список путей к файлам
        Returns:
            None
        """
        myvcs_dir = ".myvcs"

        if not os.path.exists(myvcs_dir):
            print("Репозиторий не инициализирован. Сначала выполните: python vcs.py init")
            return

        objects = ObjectStore(os.path.join(myvcs_dir, "objects"))
        index = IndexStore(os.path.join(myvcs_dir, "index"))

        for path in files:
            if not os.path.exists(path):
                print(f"Файл {path} не найден")
                continue

            with open(path, "rb") as f:
                data = f.read()

            blob_sha1 = objects.save("blob", data)
            index.add(path, blob_sha1)
            print(f"Добавлен: {path} (blob {blob_sha1[:8]})")

    def cmd_commit(self, message):
        """
        Создаёт коммит из текущего индекса.
        Args:
            message (str): сообщение коммита
        Returns:
            None
        """
        myvcs_dir = ".myvcs"

        if not os.path.exists(myvcs_dir):
            print("Репозиторий не инициализирован. Сначала выполните: python vcs.py init")
            return

        objects = ObjectStore(os.path.join(myvcs_dir, "objects"))
        index = IndexStore(os.path.join(myvcs_dir, "index"))
        refs = RefStore(
            os.path.join(myvcs_dir, "refs", "heads"),
            os.path.join(myvcs_dir, "HEAD"),
        )

        manager = CommitManager(objects, index, refs)

        try:
            commit_sha1 = manager.create_commit(message)
            print(f"Коммит {commit_sha1[:8]} создан")
            print(f"   Ветка: main")
            print(f"   Сообщение: {message}")
        except ValueError as e:
            print(f"Ошибка: {e}")

    def cmd_diff(self, file1, file2):
        """
        Сравнивает два файла и выводит изменения.
        Args:
            file1 (str): первая версия файла
            file2 (str): вторая версия файла
        Returns:
            None
        """
        old = self.file_io.read_lines(file1)
        new = self.file_io.read_lines(file2)

        diff = DiffManager()
        diff.compare(old, new)

        print(f"Изменения между {file1} и {file2}:")
        for op, line_number, content in diff.adder.to_tuple():
            print(f"  {op} строка {line_number}: {content}")
        for op, line_number, content in diff.remover.to_tuple():
            print(f"  {op} строка {line_number}: {content}")

    def cmd_diff_commits(self, commit1, commit2):
        """
        Сравнивает два коммита и выводит изменения.
        Args:
            commit1 (str): хеш первого коммита
            commit2 (str): хеш второго коммита
        Returns:
            None
        """
        myvcs_dir = ".myvcs"

        if not os.path.exists(myvcs_dir):
            print("Репозиторий не инициализирован.")
            return

        objects = ObjectStore(os.path.join(myvcs_dir, "objects"))
        index = IndexStore(os.path.join(myvcs_dir, "index"))
        refs = RefStore(
            os.path.join(myvcs_dir, "refs", "heads"),
            os.path.join(myvcs_dir, "HEAD"),
        )

        manager = CommitManager(objects, index, refs)

        try:
            c1 = manager.load_commit(commit1)
            c2 = manager.load_commit(commit2)

            tree1 = manager.read_tree(c1["tree"])
            tree2 = manager.read_tree(c2["tree"])

            all_files = set(tree1.keys()) | set(tree2.keys())

            for path in sorted(all_files):
                if path not in tree1:
                    print(f"+ Файл добавлен: {path}")
                    continue
                if path not in tree2:
                    print(f"- Файл удалён: {path}")
                    continue
                if tree1[path] == tree2[path]:
                    continue

                old_lines = manager.read_blob(tree1[path])
                new_lines = manager.read_blob(tree2[path])

                diff = DiffManager()
                diff.compare(old_lines, new_lines)

                print(f"~ Файл изменён: {path}")
                for op, line_number, content in diff.adder.to_tuple():
                    print(f"  {op} строка {line_number}: {content}")
                for op, line_number, content in diff.remover.to_tuple():
                    print(f"  {op} строка {line_number}: {content}")

        except (FileNotFoundError, ValueError) as e:
            print(f"Ошибка: {e}")

    def cmd_inspect(self):
        """
        Показывает все объекты в objects/ и их типы.
        Returns:
            None
        """
        myvcs_dir = ".myvcs"

        if not os.path.exists(myvcs_dir):
            print("Репозиторий не инициализирован.")
            return

        objects = ObjectStore(os.path.join(myvcs_dir, "objects"))
        index = IndexStore(os.path.join(myvcs_dir, "index"))
        refs = RefStore(
            os.path.join(myvcs_dir, "refs", "heads"),
            os.path.join(myvcs_dir, "HEAD"),
        )

        manager = CommitManager(objects, index, refs)
        items = manager.inspect_all()

        print(f"{'Хеш':<45} {'Тип':<10} {'Размер':>8}")
        print("-" * 65)

        for item in items:
            sha1 = item["sha1"]
            obj_type = item["type"]
            size = item["size"]
            print(f"{sha1:<45} {obj_type:<10} {size:>8}")

    def run(self):
        """
        Точка входа. Разбирает аргументы командной строки.
        Returns:
            None
        """
        parser = argparse.ArgumentParser(description="MyVCS")
        subparsers = parser.add_subparsers(dest="command")

        subparsers.add_parser("init", help="Создать репозиторий")

        p_add = subparsers.add_parser("add", help="Добавить файлы в индекс")
        p_add.add_argument("files", nargs="+")

        p_commit = subparsers.add_parser("commit", help="Создать коммит")
        p_commit.add_argument("-m", "--message", required=True)

        p_diff = subparsers.add_parser("diff", help="Сравнить файлы или коммиты")
        p_diff.add_argument("target1", help="Файл 1 или хеш коммита 1")
        p_diff.add_argument("target2", nargs="?", help="Файл 2 или хеш коммита 2")

        subparsers.add_parser("inspect", help="Показать все объекты")

        args = parser.parse_args()

        if args.command == "init":
            self.cmd_init()
        elif args.command == "add":
            self.cmd_add(args.files)
        elif args.command == "commit":
            self.cmd_commit(args.message)
        elif args.command == "diff":
            if os.path.exists(args.target1) and os.path.exists(args.target2):
                self.cmd_diff(args.target1, args.target2)
            else:
                self.cmd_diff_commits(args.target1, args.target2)
        elif args.command == "inspect":
            self.cmd_inspect()
        else:
            parser.print_help()


if __name__ == "__main__":
    VCS().run()