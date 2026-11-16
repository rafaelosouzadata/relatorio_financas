from pathlib import Path

from sqlalchemy import select, and_, create_engine, func, event, inspect, MetaData
from sqlalchemy.orm import Session
import polars as pl

from datetime import date, time, datetime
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

def relatorio(mes: str):
    md = MetaData(); md.reflect(bind=engine)

    membros = md.tables["membros"]
    entradas = md.tables["entradas"]

    mes = "".join([mes,"-01"])

    stmt = (
        select(
            membros.c.nome,
            entradas.c.valor,
            entradas.c.categoria,
            membros.c.cargo)
        .join(entradas, membros.c.id == entradas.c.id_membro)
        .where(and_(
                func.date(entradas.c.data, "start of month") == mes),
            )
        .order_by(membros.c.nome)
    )

    dfs = {}
    dfs["base"] = pl.read_database(stmt, engine)
    dfs["membros"] = dfs["base"].filter((pl.col("cargo") == "MEMBRO") & (pl.col("categoria") == "DIZIMO")).drop("cargo", "categoria")
    dfs["membros_total"] = dfs["membros"].select(pl.col("valor").sum()).item()
    dfs["obreiros"] = dfs["base"].filter((pl.col("cargo") != "MEMBRO") & (pl.col("categoria") == "DIZIMO")).drop("categoria")
    dfs["obreiros_total"] = dfs["obreiros"].select(pl.col("valor").sum()).item()
    dfs["dizimo_total"] = dfs["membros_total"] + dfs["obreiros_total"]
    dfs["ofertas"] = dfs["base"].filter(pl.col("categoria") == "OFERTA").drop("categoria")
    dfs["ofertas_total"] = dfs["ofertas"].select(pl.col("valor").sum()).item()
    dfs["entradas_total"] = dfs["dizimo_total"] + dfs["ofertas_total"]

    return dfs

if __name__ == "__main__":
    try:
        df = relatorio("2026-10")
        
        for k, v in df.items():
            print(k, v)
    except Exception as e:
        print(e)