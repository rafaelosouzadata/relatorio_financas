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


@dataclass
class Registro:
    data: date
    membro: str
    valor: float = 0.0

    def __post_init__(self):
        self.membro = self.membro.strip().upper()


class PaginaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Registro Financeiro")

        pag_registro_entrada = RegistroEntrada()
        pag_registro_entrada.setFixedSize(400, 150)

        self.setCentralWidget(pag_registro_entrada)


class RegistroEntrada(QWidget):
    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):

        self.entrada_membro = QLineEdit()
        self.entrada_membro.setPlaceholderText("Diginte o nome aqui")
        lista_membros = self._leitura_csv_membros()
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

        self.btn_salvar = QPushButton("Salvar")
        self.btn_salvar.clicked.connect(self._salvar_dados)

        widgets_entrada = {
            "Membro: ": self.entrada_membro,
            "Data: ": self.entrada_data,
            "Valor: ": self.entrada_valor,
        }
        self.pagina = QFormLayout()
        for nome, w in widgets_entrada.items():
            self.pagina.addRow(nome, w)
        self.pagina.addRow(self.btn_salvar)

        self.setLayout(self.pagina)

    def _leitura_csv_membros(self):
        arquivo = Path(__file__).parent / "membros.csv"
        df = pl.read_csv(arquivo, has_header=False)
        return df["column_0"].to_list()

    def _salvar_dados(self):

        reg = self._extrair_dados()

        corpo = f"""
        Deseja salvar esses dados?

        Membro:\t{reg.membro}
        Data:\t{reg.data.strftime("%d/%m/%Y")}
        Valor:\tR$ {reg.valor}
        """

        resp = QMessageBox.question(
            self,
            "Salvar Dados",
            corpo,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

    def _extrair_dados(self):

        reg = Registro(
            membro=self.entrada_membro.text(),
            valor=self.entrada_valor.value(),
            data=self.entrada_data.date().toPython(),
        )

        print(asdict(reg))
        return reg


if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        janela = PaginaPrincipal()
        janela.show()
        sys.exit(app.exec())
    except Exception as e:
        print(e)
