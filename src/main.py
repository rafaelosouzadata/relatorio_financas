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
class Dados_Membro:
    nome: str
    cargo: str

    def __post_init__(self):
        self.nome = self.nome.strip().upper()
        self.cargo = self.cargo.strip().upper()

    def salvar(self):
        # mod_db.salvar_banco(self, "entradas")
        pass

@dataclass
class Dados_Entrada:
    data: date
    membro: str
    categoria: str
    valor: float = 0.0
    cargo: str = field(init=False)

    def __post_init__(self):
        df = _leitura_csv_membros()
        df = df.filter(pl.col("column_0") == self.membro)
        self.cargo = df.item(0, "column_1")

        self.categoria = self.categoria.strip().upper()
        self.cargo = self.cargo.strip().upper()
        self.membro = self.membro.strip().upper()

    def salvar(self):
        # mod_db.salvar_banco(self, "entradas")
        pass


class PaginaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Registro Financeiro")

        pag_registro_entrada = RegistroEntrada()
        pag_registro_entrada.setFixedSize(400, 150)

        pag_registro_membro = RegistroMembro()
        pag_registro_membro.setFixedSize(400,100)

        abas = QTabWidget()
        
        abas.addTab(pag_registro_entrada, "Entradas")
        abas.addTab(pag_registro_membro, "Membros")

        self.setCentralWidget(abas)

class RegistroMembro(QWidget):
    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):

        self.entrada_nome = QLineEdit()
        self.entrada_cargo = QComboBox()
        cargos = ["Diacono", "Presibitero", "Pastor"]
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
        self.entrada_membro.setPlaceholderText("Diginte o nome aqui")
        lista_membros = _leitura_csv_membros()["column_0"].to_list()
        comp = QCompleter(lista_membros)
        comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        comp.setFilterMode(Qt.MatchFlag.MatchContains)
        self.entrada_membro.setCompleter(comp)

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

        self.btn_salvar = QPushButton("Salvar")
        self.btn_salvar.clicked.connect(self._salvar_dados)

        widgets_entrada = {
            "Membro: ": self.entrada_membro,
            "Data: ": self.entrada_data,
            "Valor: ": self.entrada_valor,
            "Categoria ": self.entrada_categoria,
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

        Membro:\t\t{reg.membro}
        Cargo:\t\t{reg.cargo}
        Data:\t\t{reg.data.strftime("%d/%m/%Y")}
        Valor:\t\tR$ {reg.valor}
        Categoria:\t{reg.categoria}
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

        reg = Dados_Entrada(
            membro=self.entrada_membro.text(),
            valor=self.entrada_valor.value(),
            data=self.entrada_data.date().toPython(),
            categoria=self.entrada_categoria.currentText(),
        )
        return reg


def _leitura_csv_membros():
    arquivo = Path(__file__).parent / "membros.csv"
    df = pl.read_csv(arquivo, has_header=False)
    return df


if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        janela = PaginaPrincipal()
        janela.show()
        sys.exit(app.exec())
    except Exception as e:
        print(e)
