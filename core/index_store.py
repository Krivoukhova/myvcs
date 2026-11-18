import json
import os

class IndexStore:
    """
    Управление JSON-файлом (индексом), в котором 
    хранятся пары: {"путь_к_файлу": "хеш_blob"}
    """
    def __init__(self, index_file):
        """
        Создаёт индекс и загружает его из файла.
        Args:
            index_file (str): путь к файлу index
        Returns:
            None
        """
        if index_file is None:
            raise ValueError("Путь к индексу не может быть None")

        self.index_file = index_file
        self.entries = self._load()

    def _load(self):
        """
        Загружает индекс из файла.
        Returns:
            dict: словарь {путь: хеш}
        """
        if not os.path.exists(self.index_file):
            return {}

        with open(self.index_file, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return {}
            return json.loads(content)

    def _save(self):
        """
        Сохраняет индекс в файл.
        Returns:
            None
        """
        with open(self.index_file, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, ensure_ascii=False, indent=2)

    def add(self, path, blob_sha1):
        """
        Добавляет файл в индекс.
        Args:
            path (str): путь к файлу
            blob_sha1 (str): хеш blob-объекта
        Returns:
            None
        """
        if path is None:
            raise ValueError("Путь не может быть None")
        if blob_sha1 is None:
            raise ValueError("Хеш не может быть None")

        self.entries[path] = blob_sha1
        self._save()

    def remove(self, path):
        """
        Удаляет файл из индекса.
        Args:
            path (str): путь к файлу
        Returns:
            None
        """
        if path in self.entries:
            del self.entries[path]
            self._save()

    def clear(self):
        """
        Очищает индекс полностью.
        Returns:
            None
        """
        self.entries = {}
        self._save()

    def get_files(self):
        """
        Возвращает словарь файлов в индексе.
        Returns:
            dict: {путь: хеш}
        """
        return dict(self.entries)

    def is_staged(self, path):
        """
        Проверяет, есть ли файл в индексе.
        Args:
            path (str): путь к файлу
        Returns:
            bool: True, если файл в индексе
        """
        return path in self.entries