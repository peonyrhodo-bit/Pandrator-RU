"""Install or restore only the Pandrator web assets."""
import argparse
import hashlib
import json
import shutil
import stat
import tempfile
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def is_link(path):
    info = path.lstat()
    return path.is_symlink() or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def inventory(folder):
    if is_link(folder):
        raise ValueError(f"Недопустимая ссылка: {folder}")
    found = {}
    for entry in folder.iterdir():
        if is_link(entry):
            raise ValueError(f"Недопустимая ссылка: {entry}")
        if entry.is_dir():
            for path, checksum in inventory(entry).items():
                found[f"{entry.name}/{path}"] = checksum
        elif entry.is_file():
            found[entry.name] = digest(entry)
        else:
            raise ValueError(f"Неподдерживаемый тип файла: {entry}")
    return found


def update(web, package, restore):
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    api = web / "api.py"
    if is_link(api) or digest(api) != manifest["api"]:
        raise ValueError(f"Файл приложения отличается от оригинала 0.13.0: {api}")
    current = web / "static"
    backup = web / "static.pandrator-ru-original"
    lock = web / ".pandrator-ru-lock"
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise ValueError(f"Другая операция обновления выполняется. Папка блокировки: {lock}") from error
    try:
        if restore:
            if inventory(backup) != manifest["original"]:
                raise ValueError("Резервная копия отличается от оригинала 0.13.0.")
            if not current.exists():
                backup.rename(current)
                return
            if inventory(current) != manifest["localized"]:
                raise ValueError("Текущие файлы изменились после установки. Откат остановлен.")
            incoming = None
        else:
            if backup.exists():
                raise ValueError("Резервная копия уже существует. Сначала выполните откат.")
            if inventory(current) != manifest["original"]:
                raise ValueError(f"Файлы веб-интерфейса не совпадают с оригиналом 0.13.0: {current}")
            incoming = package / "static"
            if inventory(incoming) != manifest["localized"]:
                raise ValueError("Файлы обновления повреждены. Скачайте архив повторно.")

        with tempfile.TemporaryDirectory(prefix=".pandrator-ru-", dir=web) as temp:
            temporary = Path(temp)
            if restore:
                target = temporary / "localized"
                current.rename(target)
                try:
                    backup.rename(current)
                except OSError:
                    target.rename(current)
                    raise
            else:
                target = temporary / "incoming"
                shutil.copytree(incoming, target)
                if inventory(target) != manifest["localized"]:
                    raise ValueError("Копия обновления повреждена. Исходные файлы сохранены.")
                current.rename(backup)
                try:
                    target.rename(current)
                except OSError:
                    backup.rename(current)
                    raise
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("install", "restore"))
    parser.add_argument("web", type=Path)
    args = parser.parse_args()
    try:
        update(args.web, Path(__file__).parent, args.action == "restore")
    except (OSError, ValueError) as error:
        print(f"Операция остановлена: {error}")
        print("Закройте Pandrator. Если проверка совместимости не прошла, пришлите указанный файл api.py.")
        return 1
    print("Исходный интерфейс восстановлен." if args.action == "restore" else "Русский интерфейс установлен.")
    print("Откройте Pandrator и обновите страницу в браузере.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
