from pathlib import Path
import os
import subprocess

from sqlalchemy import select, and_, create_engine, func, event, inspect, MetaData
from sqlalchemy.orm import Session
import polars as pl

from datetime import date, time, datetime
import models

BASE_DIR = Path(__file__).resolve().parent.parent
url = f"sqlite:///{BASE_DIR / 'dados.db'}"

def alembic_head(db_url = None, cwd = None):
    env = os.environ.copy()
    if db_url:
        env["DATABASE_URL"] = db_url

    v_atual = subprocess.run(
        ["uv", "run", "alembic", "current"],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
        )

    print("Revisão atual: ", v_atual.stdout.strip() or "nenhuma / banco vazio")

    atualizar = subprocess.run(
        ["uv", "run", "alembic", "upgrade", "head"],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
        )

    print(atualizar.stdout.strip())

engine = create_engine(url)
alembic_head(db_url=url)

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
    saidas = md.tables["saidas"]

    anomes = "".join([anomes,"-01"])

    stmt_entradas = (
        select(
            membros.c.nome,
            entradas.c.valor,
            entradas.c.categoria,
            membros.c.cargo,
            entradas.c.descricao)
        .join(entradas, membros.c.id == entradas.c.id_membro)
        .where(func.date(entradas.c.data, "start of month") == anomes)
        .order_by(membros.c.nome)
    )

    stmt_saidas = (
        select(
            saidas.c.categoria,
            saidas.c.valor,
            saidas.c.descricao)
        .where(func.date(saidas.c.data, "start of month") == anomes)
        .order_by(saidas.c.data)
        )

    dfs = {}
    dfs["base"] = pl.read_database(stmt_entradas, engine)
    print(dfs["base"])
    dfs["membros"] = dfs["base"].filter((pl.col("cargo") == "MEMBRO") & (pl.col("categoria") == "DIZIMO")).drop("cargo", "categoria")
    dfs["membros_total"] = dfs["membros"].select(pl.col("valor").sum()).item()
    
    dfs["obreiros"] = dfs["base"].filter((pl.col("cargo") != "MEMBRO") & (pl.col("categoria") == "DIZIMO")).drop("categoria")
    dfs["obreiros_total"] = dfs["obreiros"].select(pl.col("valor").sum()).item()
    
    dfs["dizimo_total"] = dfs["membros_total"] + dfs["obreiros_total"]
    
    dfs["ofertas"] = dfs["base"].filter(pl.col("categoria") == "OFERTA").drop("categoria")
    dfs["ofertas_total"] = dfs["ofertas"].select(pl.col("valor").sum()).item()
    
    dfs["entradas_total"] = dfs["dizimo_total"] + dfs["ofertas_total"]
    
    dfs["saidas"] = pl.read_database(stmt_saidas, engine)
    dfs["saidas_total"] = dfs["saidas"].select(pl.col("valor").sum()).item()
    
    return dfs

from openpyxl import Workbook
from openpyxl.drawing.image import Image

def relatorio_exp_excel(dfs: dict, anomes: str) -> Path:
    ABAS = [
    # (aba, chave do df, cabeçalho, chave do total)
    ("Membros",   "membros",  ["Nome", "Valor", "Descrição"],             "membros_total"),
    ("Membresia", "obreiros", ["Nome", "Valor", "Cargo", "Descrição"],    "obreiros_total"),
    ("Ofertas",   "ofertas",  ["Nome", "Valor", "Cargo", "Descrição"],    "ofertas_total"),
    ("Saídas",    "saidas",   ["Categoria", "Valor", "Descrição"], "saidas_total"),
    ]
    cabecalho = [
        ("Congregação: Jardim Roriz",),
        ("Pastor(a) Dirigente: Sidelcino Neves",),
        (f"Mês: {anomes}",),
        ("",)
    ]

    imagem = Path(".") / "dependencias" / "videira.png"

    arquivo = Path(f"Relatório_Mensal {anomes}.xlsx")

    wb = Workbook()
    wb.remove(wb.active)

    for nome_aba, chave_df, nome_colunas, chave_total in ABAS:
        ws = wb.create_sheet(title=nome_aba)
        ws.add_image(Image(str(imagem)), "A1")
        for linha in cabecalho:
            ws.append(linha)
        ws.append(nome_colunas)
        for linha in dfs[chave_df].iter_rows():
            ws.append(list(linha))
        ws.append(["Total", dfs[chave_total]])
        ws.insert_rows(idx=1, amount=5)
        auto_largura_col(ws)

    resumo = wb.create_sheet(title="Resumo")
    resumo.add_image(Image(str(imagem)), "A1")
    linhas_resumo = [
        ["Descrição", "Valor"],
        ["Dízimo do Ministério", dfs["membros_total"]],
        ["Dízimo da Membresia", dfs["obreiros_total"]],
        ["Ofertas", dfs["ofertas_total"]],
        ["Total", dfs["entradas_total"]],
        [""],
        ["Descrição", "Valor"],
        ["Total Entradas", dfs["entradas_total"]],
        ["Total Saídas", dfs["saidas_total"]],
        ["Sub Total", dfs["entradas_total"] - dfs["saidas_total"]],
    ]
    for linha in cabecalho:
        resumo.append(linha)
    for linha in linhas_resumo:
        resumo.append(linha)
    auto_largura_col(resumo)
    resumo.insert_rows(idx=1, amount=5)

    wb.save(arquivo)
    return arquivo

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