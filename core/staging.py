import os

from core.models import StageResult


class Stager:
    """
    Добавление файлов в индекс.
    """
    def __init__(self, objects, index, workdir="."):
        """
        Создаёт Stager.
        Args:
            objects (ObjectStore): хранилище объектов
            index (IndexStore): индекс
            workdir (str): корень рабочей папки проекта
        Returns:
            None
        """
        self.objects = objects
        self.index = index
        self.workdir = workdir

    def stage(self, paths):
        """
        Сохраняет содержимое файлов как blob и записывает их в индекс.
        Args:
            paths (list[str]): пути к файлам
        Returns:
            StageResult: что добавлено и какие файлы не найдены
        """
        result = StageResult()

        for path in paths:
            full = os.path.join(self.workdir, path)
            if not os.path.isfile(full):
                result.missing.append(path)
                continue

            with open(full, "rb") as f:
                data = f.read()

            blob_sha1 = self.objects.save("blob", data)
            self.index.add(path, blob_sha1)
            result.staged.append((path, blob_sha1))

        return result
