import sys
from pathlib import Path
import polars as pl

from PySide6.QtCore import (
    Qt,
    Signal,
    Slot,
    QObject,
    QTimer,
    QThread,
    QThreadPool,
    QRunnable,
    QSettings,
    QAbstractTableModel,
    QModelIndex,
    QSortFilterProxyModel,
    QEvent,
    QSize,
    QStringListModel,
    QDate,
)
from PySide6.QtGui import (
    QAction,
    QIcon,
    QPixmap,
    QFont,
    QColor,
    QPainter,
    QPen,
    QBrush,
    QKeySequence,
    QShortcut,
    QPalette,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QMainWindow,
    QDialog,
    QLabel,
    QPushButton,
    QLineEdit,
    QTextEdit,
    QPlainTextEdit,
    QCheckBox,
    QRadioButton,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QSlider,
    QProgressBar,
    QDateEdit,
    QGroupBox,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFormLayout,
    QSizePolicy,
    QTabWidget,
    QStackedWidget,
    QSplitter,
    QScrollArea,
    QListWidget,
    QListWidgetItem,
    QTableWidget,
    QTableWidgetItem,
    QTableView,
    QTreeWidget,
    QTreeWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox,
    QFileDialog,
    QInputDialog,
    QColorDialog,
    QDialogButtonBox,
    QCompleter,
)

from datetime import date, time, datetime, timedelta
from dataclasses import dataclass, field, asdict
import mod_db

@dataclass
class Dados_Saida:
    categoria: str
    descricao: str
    data: date
    valor: float = 0.0

    def __post_init__(self):
        self.descricao = self.descricao.strip()
        self.categoria = self.categoria.strip()

    def salvar(self):
        mod_db.salvar_banco(self, "saidas")
        # print(self)

@dataclass
class Dados_Membro:
    nome: str
    cargo: str

    def __post_init__(self):
        self.nome = self.nome.strip().upper()
        self.cargo = self.cargo.strip().upper()

    def salvar(self):
        mod_db.salvar_banco(self, "membros")
        # print(self)

@dataclass
class Dados_Entrada:
    data: date
    membro: str
    id_membro: int = field(init=False)
    categoria: str
    descricao: str
    valor: float = 0.0

    def __post_init__(self):

        self.categoria = self.categoria.strip().upper()
        self.membro = self.membro.strip().upper()

        df = _leitura_sql_membros()
        df = df.filter(pl.col("nome") == self.membro)
        self.id_membro = df.item(0, "id")

    def salvar(self):
        mod_db.salvar_banco(self, "entradas")
        # print(self)


class ErroVazio(Exception):
    pass

class PaginaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Registro Financeiro")

        self.pag_registro_entrada = RegistroEntrada()
        self.pag_registro_entrada.setFixedSize(400, 250)

        self.pag_registro_membro = RegistroMembro()
        self.pag_registro_membro.setFixedSize(400,100)

        self.pag_analise_dados = AnaliseDados()

        self.pag_registro_saida = RegistroSaida()

        abas = QTabWidget()
        
        tabs = {
            "Entradas":self.pag_registro_entrada,
            "Membros":self.pag_registro_membro,
            "Saidas":self.pag_registro_saida,
            "Análise":self.pag_analise_dados,
        }
        for k, v in tabs.items():
            abas.addTab(v, k)

        self.setCentralWidget(abas)
        self.pag_registro_membro.membro_criado.connect(self.pag_registro_entrada.auto_completer)

class RegistroMembro(QWidget):
    membro_criado = Signal(int)

    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):

        self.entrada_nome = QLineEdit()
        self.entrada_cargo = QComboBox()

        cargos = [
            "Membro",
            "Diacono",
            "Presibitero",
            "Pastor",
            "Missionário"
            ]

        self.entrada_cargo.addItems(cargos)
        
        dados = {
            "Nome: ": self.entrada_nome,
            "Cargo ": self.entrada_cargo
        }
        formulario = QFormLayout()
        for k, v in dados.items():
            formulario.addRow(k,v)

        btn_salvar = QPushButton("Salvar")
        btn_salvar.clicked.connect(self._salvar_dados)
        
        pagina = QVBoxLayout()
        pagina.addLayout(formulario)
        pagina.addWidget(btn_salvar)
        
        self.setLayout(pagina)

    def _salvar_dados(self):

        reg = self._extrair_dados()

        corpo = f"""
        Deseja salvar esses dados?

        Nome:\t\t{reg.nome}
        Cargo:\t\t{reg.cargo}
        """

        resp = QMessageBox.question(
            self,
            "Salvar Dados",
            corpo,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp == QMessageBox.StandardButton.Yes:
            reg.salvar()

            self.membro_criado.emit(1)


    def _extrair_dados(self):

        reg = Dados_Membro(
            nome=self.entrada_nome.text(),
            cargo=self.entrada_cargo.currentText()
        )
        return reg

class RegistroEntrada(QWidget):
    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):

        self.entrada_membro = QLineEdit()
        self.entrada_membro.setPlaceholderText("Digite o nome aqui")
        self.auto_completer(1)

        hoje = date.today()
        self.entrada_data = QDateEdit()
        self.entrada_data.setDate(QDate(hoje.year, hoje.month, hoje.day))
        self.entrada_data.setCalendarPopup(True)

        self.entrada_valor = QDoubleSpinBox()
        self.entrada_valor.setDecimals(2)
        self.entrada_valor.setRange(0, 999999)
        self.entrada_valor.setSingleStep(5)
        self.entrada_valor.setPrefix("R$ ")

        self.entrada_categoria = QComboBox()
        lista_categorias = ["Dizimo", "Oferta"]
        self.entrada_categoria.addItems(lista_categorias)

        self.entrada_descricao = QPlainTextEdit()
        self.entrada_descricao.setPlaceholderText("Digite uma descrição")

        self.btn_salvar = QPushButton("Salvar")
        self.btn_salvar.clicked.connect(self._salvar_dados)

        widgets_entrada = {
            "Membro: ": self.entrada_membro,
            "Data: ": self.entrada_data,
            "Valor: ": self.entrada_valor,
            "Categoria: ": self.entrada_categoria,
            "Descricao: ": self.entrada_descricao,
        }
        self.pagina = QFormLayout()
        for nome, w in widgets_entrada.items():
            self.pagina.addRow(nome, w)
        self.pagina.addRow(self.btn_salvar)

        self.setLayout(self.pagina)

    def _salvar_dados(self):

        reg = self._extrair_dados()
        
        if reg:
            corpo = f"""
            Deseja salvar esses dados?

            Membro:\t\t{reg.membro}
            Data:\t\t{reg.data.strftime("%d/%m/%Y")}
            Valor:\t\tR$ {reg.valor}
            Categoria:\t{reg.categoria}
            Descrição:\t{reg.descricao}
            """

            resp = QMessageBox.question(
                self,
                "Salvar Dados",
                corpo,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if resp == QMessageBox.StandardButton.Yes:
                reg.salvar()

    def _extrair_dados(self):

        try:
            self._validar_vazios({"Membro":self.entrada_membro.text()})
            self._validar_zero({"Valor":self.entrada_valor.value()})
        
            reg = Dados_Entrada(
                membro=self.entrada_membro.text(),
                valor=self.entrada_valor.value(),
                data=self.entrada_data.date().toPython(),
                categoria=self.entrada_categoria.currentText(),
                descricao=self.entrada_descricao.toPlainText()
            )

            return reg

        except ErroVazio as erro:
            QMessageBox.critical(self, "Campo Vazio", str(erro))
        except ValueError as erro:
            QMessageBox.critical(self, "Campo Inválido", str(erro))


    def _validar_vazios(self, campos):
        vazios = [nome for nome, valor in campos.items() if not valor.strip()]
        if vazios:
            raise ErroVazio(f"Preencha: {', '.join(vazios)}")

    def _validar_zero(self, campos):
        invalidos = [nome for nome, valor in campos.items() if valor <= 0]
        if invalidos:
            raise ValueError(f"Valores invalidos: {', '.join(invalidos)}")

    def auto_completer(self, sinal):
        membros_df = _leitura_sql_membros()
        comp = QCompleter(membros_df["nome"].to_list())
        comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        comp.setFilterMode(Qt.MatchFlag.MatchContains)
        self.entrada_membro.setCompleter(comp)

class RegistroSaida(QWidget):
    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):

        hoje = date.today()
        self.entrada_data = QDateEdit()
        self.entrada_data.setDate(QDate(hoje.year, hoje.month, hoje.day))
        self.entrada_data.setCalendarPopup(True)

        self.entrada_valor = QDoubleSpinBox()
        self.entrada_valor.setDecimals(2)
        self.entrada_valor.setRange(0, 999999)
        self.entrada_valor.setSingleStep(5)
        self.entrada_valor.setPrefix("R$ ")

        self.entrada_categoria = QLineEdit()

        self.entrada_descricao = QPlainTextEdit()
        self.entrada_descricao.setPlaceholderText("Digite uma descrição")

        self.btn_salvar = QPushButton("Salvar")
        self.btn_salvar.clicked.connect(self._salvar_dados)

        widgets_entrada = {
            "Data: ": self.entrada_data,
            "Valor: ": self.entrada_valor,
            "Categoria: ": self.entrada_categoria,
            "Descricao: ": self.entrada_descricao,
        }
        self.pagina = QFormLayout()
        for nome, w in widgets_entrada.items():
            self.pagina.addRow(nome, w)
        self.pagina.addRow(self.btn_salvar)

        self.setLayout(self.pagina)

    def _salvar_dados(self):

        reg = self._extrair_dados()

        corpo = f"""
        Deseja salvar esses dados?

        Data:\t\t{reg.data.strftime("%d/%m/%Y")}
        Valor:\t\tR$ {reg.valor}
        Categoria:\t{reg.categoria}
        Descrição:\t{reg.descricao}
        """

        resp = QMessageBox.question(
            self,
            "Salvar Dados",
            corpo,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp == QMessageBox.StandardButton.Yes:
            reg.salvar()

    def _extrair_dados(self):

        reg = Dados_Saida(
            valor=self.entrada_valor.value(),
            data=self.entrada_data.date().toPython(),
            categoria=self.entrada_categoria.text(),
            descricao=self.entrada_descricao.toPlainText()
        )
        return reg

class AnaliseDados(QWidget):
    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):
        self.seletor_data = QDateEdit()
        hoje = QDate.currentDate()
        self.seletor_data.setDate(hoje)
        self.seletor_data.setMaximumDate(hoje)
        self.seletor_data.setCalendarPopup(True)
        self.seletor_data.setDisplayFormat("yyyy/MM")
        self.painel = QVBoxLayout()

        self.btn_exportar = QPushButton("Exportar")
        self.btn_exportar.clicked.connect(self._exportar)

        self.painel.addWidget(self.seletor_data)
        self.painel.addWidget(self.btn_exportar)

        self.setLayout(self.painel)

    def _exportar(self):
        try:
            mod_db.orq_exportarcao(self._extrair_dados())
        except Exception as e:
            # print("Sem dados para esse dia")
            print(e)

    def _extrair_dados(self):

        data = self.seletor_data.date()
        ano = data.year()
        mes = data.toString("MM")
        anomes = "-".join([f"{ano}",f"{mes}"])
        return anomes

def _leitura_sql_membros():
    membros_df = mod_db.copiar_dados("membros")
    return membros_df.sort("nome")

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        janela = PaginaPrincipal()
        janela.show()
        sys.exit(app.exec())
    except Exception as e:
        print(e)
