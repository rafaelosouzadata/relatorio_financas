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
                descricao=reg.descricao
            )
        case "membros":
            registro = models.Membros(
                nome=reg.nome,
                cargo=reg.cargo
            )
        case "saidas":
            registro = models.Saidas(
                categoria=reg.categoria,
                data=reg.data,
                descricao=reg.descricao,
                valor=reg.valor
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

def relatorio_pesquisa(anomes: str):
    md = MetaData(); md.reflect(bind=engine)

    membros = md.tables["membros"]
    entradas = md.tables["entradas"]

    anomes = "".join([anomes,"-01"])

    stmt = (
        select(
            membros.c.nome,
            entradas.c.valor,
            entradas.c.categoria,
            membros.c.cargo)
        .join(entradas, membros.c.id == entradas.c.id_membro)
        .where(and_(
                func.date(entradas.c.data, "start of month") == anomes),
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

def relatorio_exp_excel(dfs: dict, anomes: str):
    import xlsxwriter
    import openpyxl

    arquivo = Path(f"Relatório_Mensal {anomes}.xlsx")
    with xlsxwriter.Workbook(arquivo) as workbook:
        dfs["membros"].write_excel(workbook=workbook, worksheet="Membros")
        dfs["obreiros"].write_excel(workbook=workbook, worksheet="Membresia")
        dfs["ofertas"].write_excel(workbook=workbook, worksheet="Ofertas")

    wb = openpyxl.load_workbook(arquivo)

    membros = wb["Membros"]
    obreiros = wb["Membresia"]
    ofertas = wb["Ofertas"]

    membros.append(["Total", dfs["membros_total"]])
    obreiros.append(["Total", dfs["obreiros_total"]])
    ofertas.append(["Total", dfs["ofertas_total"]])

    auto_largura_col(membros)
    auto_largura_col(obreiros)
    auto_largura_col(ofertas)

    wb.save(arquivo)

def auto_largura_col(ws):
    for coluna in ws.columns:
        max_comprimento = 0
        coluna_letra = coluna[
          0
        ].column_letter  

        for celula in coluna:
            if celula.value:
                comprimento = len(str(celula.value))
                if comprimento > max_comprimento:
                    max_comprimento = comprimento

        nova_largura = max(max_comprimento + 3, 10)
        ws.column_dimensions[coluna_letra].width = nova_largura

def orq_exportarcao(anomes):
    dfs = relatorio_pesquisa(anomes)
    relatorio_exp_excel(dfs, anomes)

    print("Exportação Concluída")

if __name__ == "__main__":
    try:
        df = relatorio_pesquisa("2026-11")
        
        for k, v in df.items():
            print(k, v)

        relatorio_exp_excel(df)

        print("relatório salvo")
    except Exception as e:
        print(e)