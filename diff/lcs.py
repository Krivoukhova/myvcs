class LCS:
    """
    Алгоритм наибольшей общей подпоследовательности
    для сравнения двух версий файла.
    """
    def __init__(self):
        """
        Создаёт объект LCS.
        Returns:
            None
        """
        pass

    def build_table(self, old, new):
        """
        Строит таблицу длин LCS.
        Args:
            old (list[str]): строки старой версии
            new (list[str]): строки новой версии
        Returns:
            list[list[int]]: таблица (len(old)+1) x (len(new)+1)
        """
        n, m = len(old), len(new)
        dp = [[0] * (m + 1) for _ in range(n + 1)]

        for i in range(1, n + 1):
            for j in range(1, m + 1):
                if old[i - 1] == new[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

        return dp

    def compare(self, old, new):
        """
        Сравнивает две версии и возвращает кортеж изменений.
        Args:
            old (list[str]): строки старой версии
            new (list[str]): строки новой версии
        Returns:
            tuple: кортеж изменений ('+' или '-', номер, содержимое)
        """
        if old is None:
            raise ValueError("Старая версия не может быть None")
        if new is None:
            raise ValueError("Новая версия не может быть None")

        dp = self.build_table(old, new)
        changes = []
        i, j = len(old), len(new)

        while i > 0 or j > 0:
            if i > 0 and j > 0 and old[i - 1] == new[j - 1]:
                i -= 1
                j -= 1
            elif j > 0 and (i == 0 or dp[i][j - 1] >= dp[i - 1][j]):
                changes.append(('+', j, new[j - 1]))
                j -= 1
            else:
                changes.append(('-', i, old[i - 1]))
                i -= 1

        changes.reverse()
        return tuple(changes)