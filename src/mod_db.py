from pathlib import Path

from sqlalchemy import select, create_engine, event, inspect
from sqlalchemy.orm import Session
import polars as pl

import models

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


def salvar_banco(reg, tabela: str):
    match tabela:
        case "entradas":
            registro = models.Entradas(
                id_membro=reg.id_membro,
                valor=reg.valor,
                data=reg.data,
                categoria=reg.categoria,
            )
        case "membros":
            registro = models.Membros(
                nome=reg.nome,
                cargo=reg.cargo
            )

    with Session(engine) as session, session.begin():
        session.add(registro)

    print("salvamento concluido!")

def copiar_dados(nome_tabela: str):
    match nome_tabela:
        case "membros":
            tabela = models.Membros

    stmt = select(tabela)
    
    df = pl.read_database(stmt, engine)
    return df



if __name__ == "__main__":
    copiar_dados("membros")