# modules/dialogs.py
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QGroupBox, QDialogButtonBox, QTableWidget, 
    QTableWidgetItem, QRadioButton, QButtonGroup
)
from PyQt5.QtCore import pyqtSignal
from .constants import ELEMENT_Z
from .custom_widgets import HoverDelegate

class CrystalInputDialog(QDialog):
    """
    結晶構造を入力するためのダイアログ（再利用設計・安定版）。
    メインウィンドウで一度だけ作成され、表示/非表示が切り替えられる。
    """
    # OKボタンが押されたときに、入力データを送信するためのカスタムシグナル
    data_accepted = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Input Crystal")
        self.setMinimumSize(600, 500)
        
        # UIの構築
        layout = QVBoxLayout(self)
        lattice_group = QGroupBox("Lattice"); top_lattice_layout = QGridLayout(lattice_group)
        crystal_system_group = QGroupBox("Crystal System"); radio_layout = QGridLayout(crystal_system_group)
        self.radio_cubic = QRadioButton("Cubic"); self.radio_hexagonal = QRadioButton("Hexagonal"); self.radio_tetragonal = QRadioButton("Tetragonal"); self.radio_trigonal = QRadioButton("Trigonal"); self.radio_orthorhombic = QRadioButton("Orthorhombic"); self.radio_monoclinic = QRadioButton("Monoclinic"); self.radio_triclinic = QRadioButton("Triclinic")
        radio_layout.addWidget(self.radio_cubic, 0, 0); radio_layout.addWidget(self.radio_hexagonal, 1, 0); radio_layout.addWidget(self.radio_tetragonal, 2, 0); radio_layout.addWidget(self.radio_trigonal, 3, 0); radio_layout.addWidget(self.radio_orthorhombic, 0, 1); radio_layout.addWidget(self.radio_monoclinic, 1, 1); radio_layout.addWidget(self.radio_triclinic, 2, 1)
        top_lattice_layout.addWidget(crystal_system_group, 0, 0, 2, 1)
        params_group = QGroupBox("Lattice Parameters"); params_layout = QGridLayout(params_group)
        self.a_input = QLineEdit(); self.b_input = QLineEdit(); self.c_input = QLineEdit(); self.alpha_input = QLineEdit(); self.beta_input = QLineEdit(); self.gamma_input = QLineEdit()
        params_layout.addWidget(QLabel("a :"), 0, 0); params_layout.addWidget(self.a_input, 0, 1); params_layout.addWidget(QLabel("alpha :"), 0, 2); params_layout.addWidget(self.alpha_input, 0, 3); params_layout.addWidget(QLabel("b :"), 1, 0); params_layout.addWidget(self.b_input, 1, 1); params_layout.addWidget(QLabel("beta :"), 1, 2); params_layout.addWidget(self.beta_input, 1, 3); params_layout.addWidget(QLabel("c :"), 2, 0); params_layout.addWidget(self.c_input, 2, 1); params_layout.addWidget(QLabel("gamma :"), 2, 2); params_layout.addWidget(self.gamma_input, 2, 3)
        top_lattice_layout.addWidget(params_group, 0, 1); layout.addWidget(lattice_group)
        unit_cell_group = QGroupBox("Unit Cell"); unit_cell_layout = QVBoxLayout(unit_cell_group)
        self.atom_table = QTableWidget(); self.atom_table.setColumnCount(5); self.atom_table.setHorizontalHeaderLabels(["", "Atom", "x", "y", "z"])
        table_buttons_layout = QHBoxLayout(); add_row_button = QPushButton("Add Atom"); remove_row_button = QPushButton("Remove Last Atom"); add_row_button.clicked.connect(self.add_atom_row); remove_row_button.clicked.connect(self.remove_atom_row); table_buttons_layout.addStretch(); table_buttons_layout.addWidget(add_row_button); table_buttons_layout.addWidget(remove_row_button)
        unit_cell_layout.addLayout(table_buttons_layout); unit_cell_layout.addWidget(self.atom_table); layout.addWidget(unit_cell_group)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self._on_accept) # OKボタンはカスタムメソッドに接続
        button_box.rejected.connect(self.hide)       # Cancelボタンは単にダイアログを隠す
        layout.addWidget(button_box)
        
        self.button_group = QButtonGroup(); self.button_group.addButton(self.radio_cubic); self.button_group.addButton(self.radio_hexagonal); self.button_group.addButton(self.radio_tetragonal); self.button_group.addButton(self.radio_trigonal); self.button_group.addButton(self.radio_orthorhombic); self.button_group.addButton(self.radio_monoclinic); self.button_group.addButton(self.radio_triclinic)
        self.button_group.buttonClicked.connect(self._update_lattice_constraints)
        self.atom_delegate = HoverDelegate(self)

    def _on_accept(self):
        """OKボタンが押された時の処理。データを検証し、シグナルを送信して自身を隠す。"""
        data, is_valid = self._get_data()
        if is_valid:
            self.data_accepted.emit(data)
            self.hide()
        else:
            print("Warning: Invalid data, please check lattice parameters.")

    def populate_data(self, params):
        """ダイアログを開く際に、メインウィンドウの現在の値でUIを更新する"""
        self.a_input.setText(params.get('a', '')); self.b_input.setText(params.get('b', '')); self.c_input.setText(params.get('c', '')); self.alpha_input.setText(params.get('alpha', '')); self.beta_input.setText(params.get('beta', '')); self.gamma_input.setText(params.get('gamma', ''))
        while self.atom_table.rowCount() > 0: self.atom_table.removeRow(0)
        if 'atoms' in params and params['atoms']:
            for atom in params['atoms']: self.add_atom_row(atom)
        else: self.add_atom_row()
        self.radio_triclinic.setChecked(True)
        self._update_lattice_constraints()

    def _set_read_only(self, widget, is_read_only):
        """ウィジェットの読み取り専用状態とスタイルを同時に設定するヘルパー関数"""
        widget.setReadOnly(is_read_only)
        if is_read_only:
            widget.setStyleSheet("background-color: #f0f0f0; color: #777;")
        else:
            widget.setStyleSheet("")

    def _update_lattice_constraints(self):
        """ラジオボタンに応じて、入力欄の有効/無効化とリアルタイムの自動入力を設定する"""
        for inp in [self.a_input, self.b_input, self.c_input, self.alpha_input, self.beta_input, self.gamma_input]: self._set_read_only(inp, False)
        try: self.a_input.textChanged.disconnect()
        except TypeError: pass
        try: self.alpha_input.textChanged.disconnect()
        except TypeError: pass
        
        if self.radio_cubic.isChecked():
            self.b_input.setText(self.a_input.text()); self.c_input.setText(self.a_input.text())
            self.alpha_input.setText("90"); self.beta_input.setText("90"); self.gamma_input.setText("90")
            for inp in [self.b_input, self.c_input, self.alpha_input, self.beta_input, self.gamma_input]: self._set_read_only(inp, True)
            self.a_input.textChanged.connect(lambda text: (self.b_input.setText(text), self.c_input.setText(text)))
        elif self.radio_hexagonal.isChecked():
            self.b_input.setText(self.a_input.text())
            self.alpha_input.setText("90"); self.beta_input.setText("90"); self.gamma_input.setText("120")
            for inp in [self.b_input, self.alpha_input, self.beta_input, self.gamma_input]: self._set_read_only(inp, True)
            self.a_input.textChanged.connect(self.b_input.setText)
        elif self.radio_tetragonal.isChecked():
            self.b_input.setText(self.a_input.text())
            self.alpha_input.setText("90"); self.beta_input.setText("90"); self.gamma_input.setText("90")
            for inp in [self.b_input, self.alpha_input, self.beta_input, self.gamma_input]: self._set_read_only(inp, True)
            self.a_input.textChanged.connect(self.b_input.setText)
        elif self.radio_trigonal.isChecked():
            self.b_input.setText(self.a_input.text()); self.c_input.setText(self.a_input.text())
            self.beta_input.setText(self.alpha_input.text()); self.gamma_input.setText(self.alpha_input.text())
            for inp in [self.b_input, self.c_input, self.beta_input, self.gamma_input]: self._set_read_only(inp, True)
            self.a_input.textChanged.connect(lambda text: (self.b_input.setText(text), self.c_input.setText(text)))
            self.alpha_input.textChanged.connect(lambda text: (self.beta_input.setText(text), self.gamma_input.setText(text)))
        elif self.radio_orthorhombic.isChecked():
            self.alpha_input.setText("90"); self.beta_input.setText("90"); self.gamma_input.setText("90")
            for inp in [self.alpha_input, self.beta_input, self.gamma_input]: self._set_read_only(inp, True)
        elif self.radio_monoclinic.isChecked():
            self.alpha_input.setText("90"); self.gamma_input.setText("90")
            for inp in [self.alpha_input, self.gamma_input]: self._set_read_only(inp, True)

    def _get_data(self):
        """UIからデータを収集し、検証する。データと検証結果(bool)を返す。"""
        try:
            data = {'a': str(float(self.a_input.text())), 'b': str(float(self.b_input.text())), 'c': str(float(self.c_input.text())), 'alpha': str(float(self.alpha_input.text())), 'beta': str(float(self.beta_input.text())), 'gamma': str(float(self.gamma_input.text()))}
        except (ValueError, TypeError): return {}, False
        atoms = []
        for row in range(self.atom_table.rowCount()):
            try:
                combo = self.atom_table.cellWidget(row, 1); x_item = self.atom_table.item(row, 2); y_item = self.atom_table.item(row, 3); z_item = self.atom_table.item(row, 4)
                if combo and x_item and y_item and z_item and x_item.text() and y_item.text() and z_item.text():
                    symbol = combo.currentText().split(' ')[1]; atoms.append({'symbol': symbol, 'x': float(x_item.text()), 'y': float(y_item.text()), 'z': float(z_item.text())})
            except (ValueError, IndexError): continue
        data['atoms'] = atoms
        return data, True

    def add_atom_row(self, atom_data=None):
        row_position = self.atom_table.rowCount(); self.atom_table.insertRow(row_position)
        atom_combo = QComboBox(); atom_combo.view().setItemDelegate(self.atom_delegate); elements = [f"{z} {s}" for s, z in ELEMENT_Z.items()]
        atom_combo.addItems(sorted(elements, key=lambda x: int(x.split(' ')[0]))); self.atom_table.setCellWidget(row_position, 1, atom_combo)
        if atom_data:
            symbol = atom_data.get('symbol', ''); z = ELEMENT_Z.get(symbol, 0)
            symbol_to_find = f"{z} {symbol}" if z > 0 else symbol; index = atom_combo.findText(symbol_to_find)
            if index != -1: atom_combo.setCurrentIndex(index)
            self.atom_table.setItem(row_position, 2, QTableWidgetItem(str(atom_data.get('x', '')))); self.atom_table.setItem(row_position, 3, QTableWidgetItem(str(atom_data.get('y', '')))); self.atom_table.setItem(row_position, 4, QTableWidgetItem(str(atom_data.get('z', ''))))
        else: self.atom_table.setItem(row_position, 2, QTableWidgetItem("0.0")); self.atom_table.setItem(row_position, 3, QTableWidgetItem("0.0")); self.atom_table.setItem(row_position, 4, QTableWidgetItem("0.0"))
        
    def remove_atom_row(self):
        if self.atom_table.rowCount() > 0: self.atom_table.removeRow(self.atom_table.rowCount() - 1)