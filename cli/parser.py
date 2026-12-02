import argparse


def build_parser(commands):
    """
    Строит парсер аргументов из списка команд.
    Для каждой команды берутся имя, краткая справка (help), подробное
    описание (description) и примеры (epilog): их показывает
    `python vcs.py <команда> -h`.
    Args:
        commands (list[Command]): зарегистрированные команды
    Returns:
        argparse.ArgumentParser: готовый парсер
    """
    parser = argparse.ArgumentParser(
        prog="vcs.py",
        description="MyVCS — система контроля версий",
        epilog="Справка по команде: python vcs.py <команда> -h",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", title="команды",
                                       metavar="<команда>")

    for command in commands:
        sub = subparsers.add_parser(
            command.name,
            help=command.help,
            description=command.description or command.help,
            epilog=command.epilog,
            formatter_class=argparse.RawDescriptionHelpFormatter)
        command.configure(sub)
        sub.set_defaults(handler=command)

    return parser
