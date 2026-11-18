class LineRemover:
    """
    Удаление строк.
    Каждая операция кортеж ('-', номер_строки, содержимое).
    """
    def __init__(self):
        """
        Создаёт пустой список операций удаления.
        """
        self.operations = []

    def remove(self, line_number, content):
        """
        Добавляет операцию удаления строки.
        Args:
            line_number (int): номер строки
            content (str): содержимое строки
        Returns:
            None
        """
        if line_number is None:
            raise ValueError("Номер строки не может быть None")
        if content is None:
            raise ValueError("Содержимое строки не может быть None")
        if not isinstance(line_number, int):
            raise TypeError("Номер строки должен быть целым числом")
        if line_number < 1:
            raise ValueError("Номер строки должен быть >= 1")

        self.operations.append(('-', line_number, content))

    def apply(self, lines):
        """
        Применяет все сохранённые удаления к списку строк.
        Args:
            lines (list[str]): исходный список строк
        Returns:
            list[str]: новый список строк без удалённых строк
        """
        if lines is None:
            raise ValueError("Список строк не может быть None")

        result = list(lines)
        for _, line_number, _content in reversed(self.operations):
            result.pop(line_number - 1)
        return result

    def to_tuple(self):
        """
        Преобразует операции в кортеж для сохранения.
        Returns:
            tuple: кортеж операций вида ('-', номер, содержимое)
        """
        return tuple(self.operations)

    def from_tuple(self, data):
        """
        Загружает операции из кортежа.
        Args:
            data (tuple): кортеж операций
        Returns:
            None
        """
        if data is None:
            raise ValueError("Кортеж операций не может быть None")

        self.operations = list(data)

    def __len__(self):
        """
        Возвращает количество операций удаления.
        Returns:
            int: количество операций
        """
        return len(self.operations)

    def __repr__(self):
        """
        Возвращает строковое представление объекта.
        Returns:
            str: строка вида "LineRemover(N операций)"
        """
        return f"LineRemover({len(self.operations)} операций)"