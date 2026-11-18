from diff.lcs import LCS
from diff.line_adder import LineAdder
from diff.line_remover import LineRemover


class DiffManager:
    """
    Связка алгоритма LCS с LineAdder и LineRemover.
    """
    def __init__(self):
        """
        Создаёт объект DiffManager.
        Returns:
            None
        """
        self.lcs = LCS()
        self.adder = LineAdder()
        self.remover = LineRemover()

    def compare(self, old, new):
        """
        Сравнивает две версии и раскладывает изменения.
        Args:
            old (list[str]): старая версия файла
            new (list[str]): новая версия файла
        Returns:
            None
        """
        if old is None:
            raise ValueError("Старая версия не может быть None")
        if new is None:
            raise ValueError("Новая версия не может быть None")

        changes = self.lcs.compare(old, new)

        for op, line_number, content in changes:
            if op == '+':
                self.adder.add(line_number, content)
            elif op == '-':
                self.remover.remove(line_number, content)

    def apply(self, old):
        """
        Применяет изменения к старой версии.
        Args:
            old (list[str]): старая версия файла
        Returns:
            list[str]: новая версия файла
        """
        if old is None:
            raise ValueError("Старая версия не может быть None")

        result = self.remover.apply(old)
        result = self.adder.apply(result)
        return result

    def to_dict(self):
        """
        Возвращает изменения в виде словаря.
        Returns:
            dict: {'added': tuple, 'removed': tuple}
        """
        return {
            'added': self.adder.to_tuple(),
            'removed': self.remover.to_tuple(),
        }

    def from_dict(self, data):
        """
        Загружает изменения из словаря.
        Args:
            data (dict): {'added': tuple, 'removed': tuple}
        Returns:
            None
        """
        if data is None:
            raise ValueError("Словарь изменений не может быть None")
        if 'added' not in data or 'removed' not in data:
            raise ValueError("Словарь должен содержать 'added' и 'removed'")

        self.adder.from_tuple(data['added'])
        self.remover.from_tuple(data['removed'])

    def __repr__(self):
        """
        Возвращает строковое представление.
        Returns:
            str: строка вида "DiffManager(+N, -M)"
        """
        return f"DiffManager(+{len(self.adder)}, -{len(self.remover)})"