import sys

import polars as pl

from PySide6.QtCore import (
    Qt, Signal, Slot, QObject, QTimer, QThread, QThreadPool, QRunnable,
    QSettings, QAbstractTableModel, QModelIndex, QSortFilterProxyModel,
    QEvent, QSize, QStringListModel,QDate,
)
from PySide6.QtGui import (
    QAction, QIcon, QPixmap, QFont, QColor, QPainter, QPen, QBrush,
    QKeySequence, QShortcut, QPalette, QTextCursor,
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QMainWindow, QDialog, QLabel, QPushButton,
    QLineEdit, QTextEdit, QPlainTextEdit, QCheckBox, QRadioButton, QComboBox,
    QSpinBox, QDoubleSpinBox, QSlider, QProgressBar, QDateEdit, QGroupBox,
    QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout, QSizePolicy,
    QTabWidget, QStackedWidget, QSplitter, QScrollArea,
    QListWidget, QListWidgetItem, QTableWidget, QTableWidgetItem, QTableView,
    QTreeWidget, QTreeWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox, QFileDialog, QInputDialog, QColorDialog, QDialogButtonBox,
    QCompleter,
)

from datetime import date, time, datetime, timedelta

class PaginaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Registro Financeiro")

        pag_registro_entrada = RegistroEntrada()

        self.setCentralWidget(pag_registro_entrada)


class RegistroEntrada(QWidget):
    def __init__(self):
        super().__init__()
        self._montar_ui()

    def _montar_ui(self):
        """

        """
        self.entrada_membro = QLineEdit()
        self.entrada_membro.setPlaceholderText("Diginte o nome aqui")

        hoje = date.today()
        self.entrada_data = QDateEdit()
        self.entrada_data.setDate(
            QDate(hoje.year, hoje.month, hoje.day)
            )
        self.entrada_data.setCalendarPopup(True)

        self.entrada_valor = QDoubleSpinBox()
        self.entrada_valor.setDecimals(2)
        self.entrada_valor.setRange(0, 999999)
        self.entrada_valor.setPrefix("R$ ")

        self.btn_salvar = QPushButton("Salvar")

        widgets = {"Membro: ": self.entrada_membro,
                   "Data: ": self.entrada_data,
                   "Valor: ": self.entrada_valor}

        self.pagina = QFormLayout()

        for nome, w in widgets.items():
            self.pagina.addRow(nome, w)

        self.pagina.addRow(self.btn_salvar)
        self.setLayout(self.pagina)

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        janela = PaginaPrincipal()
        janela.show()
        sys.exit(app.exec())
    except Exception as e:
        print(e)