def decode_text(data):
    """
    Декодирует байты в текст, учитывая BOM. Windows PowerShell при
    перенаправлении (echo ... > file) сохраняет файлы в UTF-16, а
    некоторые редакторы добавляют BOM к UTF-8.
    Args:
        data (bytes): содержимое файла
    Returns:
        str: текст
    """
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    return data.decode("utf-8")


def split_lines(text):
    """
    Разбивает текст на непустые строки без символов конца строки.
    Args:
        text (str): текст
    Returns:
        list[str]: непустые строки
    """
    return [line.rstrip() for line in text.splitlines() if line.strip() != ""]
