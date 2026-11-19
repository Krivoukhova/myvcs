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

    @staticmethod
    def decode(data):
        """
        Декодирует байты в текст. Понимает UTF-8, UTF-8 с BOM и UTF-16
        (так PowerShell сохраняет файлы после echo > file).
        """
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            return data.decode("utf-16", errors="replace")
        return data.decode("utf-8-sig", errors="replace")

    @staticmethod
    def split_lines(text):
        """Возвращает непустые строки текста без символов конца строки."""
        return [line.rstrip() for line in text.splitlines() if line.strip()]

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

        with open(path, "rb") as f:
            return self.split_lines(self.decode(f.read()))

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