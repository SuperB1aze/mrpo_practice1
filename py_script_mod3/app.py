from __future__ import annotations

from shoe_store import DB_CONFIG, Database, ShoeStoreApp
from shoe_store.utils import show_startup_error


def main() -> None:
    database = Database(DB_CONFIG)

    try:
        database.ping()
    except Exception as error:
        show_startup_error(
            "Ошибка подключения",
            "Не удалось подключиться к PostgreSQL.\n\n"
            f"Подробности: {error}",
        )
        return

    app = ShoeStoreApp(database)
    app.mainloop()


if __name__ == "__main__":
    main()


"""94d5ous@gmail.com - uzWC67 / uth4iz@mail.com - 2L6KZG / tjde7c@yahoo.com - YOyhfR"""