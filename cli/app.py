import sys

from cli.commands import ALL_COMMANDS
from cli.parser import build_parser
from core.errors import VCSError


def main(argv=None):
    """
    Точка входа CLI: разбирает аргументы, запускает команду, превращает
    ожидаемые ошибки в сообщение «Ошибка: ...».
    Returns:
        int: код возврата процесса
    """
    parser = build_parser(ALL_COMMANDS)
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 1

    try:
        return args.handler.run(args)
    except VCSError as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1
