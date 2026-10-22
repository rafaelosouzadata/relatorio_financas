from pathlib import Path

from sqlalchemy import create_engine, event, inspect

BASE_DIR = Path(__file__).resolve().parent.parent
url = f"sqlite:///{BASE_DIR / 'dados.db'}"

engine = create_engine(url)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_table_names():
    insp = inspect(engine)
    return insp.get_table_names()


def get_columns(tabela):
    insp = inspect(engine)
    return insp.get_columns(tabela)
