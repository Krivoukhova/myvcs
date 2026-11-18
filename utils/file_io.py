class FileIO:
    """
    Класс для чтения и записи текстовых файлов.
    """
    def __init__(self):
        """
        Создаёт объект FileIO.
        Returns:
            None
        """
        pass

    def read_lines(self, path):
        """
        Читает текстовый файл и возвращает список непустых строк.
        Args:
            path (str): путь к файлу
        Returns:
            list[str]: список строк файла
        """
        if path is None:
            raise ValueError("Путь к файлу не может быть None")

        with open(path, "r", encoding="utf-8") as f:
            return [line.rstrip() for line in f if line.strip() != ""]

    def write_lines(self, path, lines):
        """
        Записывает список строк в файл.
        Args:
            path (str): путь к файлу
            lines (list[str]): строки для записи
        Returns:
            None
        """
        if path is None:
            raise ValueError("Путь к файлу не может быть None")
        if lines is None:
            raise ValueError("Список строк не может быть None")

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))