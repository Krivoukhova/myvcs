import os
import zlib
import hashlib

from core.errors import VCSError

class ObjectStore:
    """
    Хранилище объектов.
    """
    def __init__(self, objects_dir):
        """
        Создаёт хранилище объектов.
        Args:
            objects_dir (str): путь к папке objects/
        Returns:
            None
        """
        if objects_dir is None:
            raise ValueError("Путь к objects не может быть None")
        self.objects_dir = objects_dir

    def save(self, obj_type, data):
        """
        Сохраняет объект в хранилище.
        Args:
            obj_type (str): тип объекта ("blob", "tree", "commit")
            data (bytes): содержимое объекта
        Returns:
            str: SHA-1 хеш сохранённого объекта
        """
        if obj_type is None:
            raise ValueError("Тип объекта не может быть None")
        if data is None:
            raise ValueError("Данные объекта не могут быть None")
        if not isinstance(data, bytes):
            raise TypeError("Данные должны быть типа bytes")

        header = f"{obj_type} {len(data)}\0".encode("utf-8")
        full_data = header + data
        sha1 = hashlib.sha1(full_data).hexdigest()

        obj_dir = os.path.join(self.objects_dir, sha1[:2])
        obj_path = os.path.join(obj_dir, sha1[2:])

        if os.path.exists(obj_path):
            return sha1

        os.makedirs(obj_dir, exist_ok=True)
        with open(obj_path, "wb") as f:
            f.write(zlib.compress(full_data))

        return sha1

    def load(self, sha1):
        """
        Загружает объект по хешу.
        Args:
            sha1 (str): SHA-1 хеш объекта
        Returns:
            tuple: (тип, данные)
        """
        if sha1 is None:
            raise ValueError("Хеш не может быть None")

        obj_path = os.path.join(self.objects_dir, sha1[:2], sha1[2:])

        if not os.path.exists(obj_path):
            raise VCSError(f"Объект {sha1} не найден")

        with open(obj_path, "rb") as f:
            full_data = zlib.decompress(f.read())

        header, data = full_data.split(b"\0", 1)
        obj_type = header.split(b" ")[0].decode("utf-8")

        return obj_type, data

    def exists(self, sha1):
        """
        Проверяет наличие объекта.
        Args:
            sha1 (str): SHA-1 хеш объекта
        Returns:
            bool: True, если объект есть
        """
        if sha1 is None:
            raise ValueError("Хеш не может быть None")

        obj_path = os.path.join(self.objects_dir, sha1[:2], sha1[2:])
        return os.path.exists(obj_path)

    def delete(self, sha1):
        """Удаляет объект. Возвращает True, если он существовал."""
        path = os.path.join(self.objects_dir, sha1[:2], sha1[2:])
        if not os.path.exists(path):
            return False
        os.remove(path)
        return True

    def find_by_prefix(self, prefix):
        """Возвращает полные хеши объектов, начинающиеся с prefix."""
        folder = os.path.join(self.objects_dir, prefix[:2])
        if not os.path.isdir(folder):
            return []
        return [prefix[:2] + n for n in os.listdir(folder)
                if (prefix[:2] + n).startswith(prefix)]

    def list_objects(self):
        """Возвращает [(хеш, тип, размер)] для всех объектов."""
        result = []
        for folder in sorted(os.listdir(self.objects_dir)):
            for name in sorted(os.listdir(os.path.join(self.objects_dir, folder))):
                obj_type, data = self.load(folder + name)
                result.append((folder + name, obj_type, len(data)))
        return result
