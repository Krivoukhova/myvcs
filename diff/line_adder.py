class LineAdder:
    """
    Добавление строк.
    Каждая операция кортеж ('+', номер_строки, содержимое).
    """
    def __init__(self):
        """
        Создаёт пустой список операций добавления.
        """
        self.operations = []

    def add(self, line_number, content):
        """
        Добавляет операцию добавления строки.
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

        self.operations.append(('+', line_number, content))

    def apply(self, lines):
        """
        Применяет все сохранённые добавления к списку строк.
        Args:
            lines (list[str]): исходный список строк
        Returns:
            list[str]: новый список строк с добавленными строками
        """
        if lines is None:
            raise ValueError("Список строк не может быть None")

        result = list(lines)
        for _, line_number, content in reversed(self.operations):
            result.insert(line_number - 1, content)
        return result

    def to_tuple(self):
        """
        Преобразует операции в кортеж для сохранения.
        Returns:
            tuple: кортеж операций вида ('+', номер, содержимое)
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
        Возвращает количество операций добавления.
        Returns:
            int: количество операций
        """
        return len(self.operations)

    def __repr__(self):
        """
        Возвращает строковое представление объекта.
        Returns:
            str: строка вида "LineAdder(N операций)"
        """
        return f"LineAdder({len(self.operations)} операций)"