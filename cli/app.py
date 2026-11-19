import argparse
import sys

from cli.commands import ALL_COMMANDS
from core.errors import VCSError


def build_parser():
    """Строит парсер аргументов из списка команд."""
    parser = argparse.ArgumentParser(prog="vcs.py", description="MyVCS")
    subparsers = parser.add_subparsers(dest="command")
    for command in ALL_COMMANDS:
        sub = subparsers.add_parser(command.name, help=command.help)
        command.configure(sub)
        sub.set_defaults(handler=command)
    return parser


def main(argv=None):
    """
    Точка входа CLI: разбирает аргументы, запускает команду, превращает
    ожидаемые ошибки в сообщение «Ошибка: ...».
    Returns:
        int: код возврата процесса
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 1

    try:
        return args.handler.run(args)
    except VCSError as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1
