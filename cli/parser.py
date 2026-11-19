import argparse


def build_parser(commands):
    """
    Строит парсер аргументов из списка команд.
    Args:
        commands (list[Command]): зарегистрированные команды
    Returns:
        argparse.ArgumentParser: готовый парсер
    """
    parser = argparse.ArgumentParser(prog="vcs.py", description="MyVCS")
    subparsers = parser.add_subparsers(dest="command")

    for command in commands:
        sub = subparsers.add_parser(command.name, help=command.help)
        command.configure(sub)
        sub.set_defaults(handler=command)

    return parser
