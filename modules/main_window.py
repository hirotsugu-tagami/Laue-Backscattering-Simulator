# modules/main_window.py
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QSlider, QFileDialog, QGroupBox,
    QSpinBox, QDoubleSpinBox, QFrame
)
from PyQt5.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt5.QtGui import QPainter, QPixmap, QPen, QColor, QFont

from .dialogs import CrystalInputDialog
from .custom_widgets import DetectorMapLabel, MplCanvas, HoverDelegate
from .constants import ELEMENT_Z

class LaueSimulatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._initialize_parameters()
        # CrystalInputDialogを一度だけ作成し、インスタンス変数として保持
        self.crystal_dialog = CrystalInputDialog(self)
        # ダイアログのdata_acceptedシグナルを、データ処理メソッドに接続
        self.crystal_dialog.data_accepted.connect(self._update_crystal_data)
        self._setup_ui()
        
    def showEvent(self, event):
        super().showEvent(event)
        if not hasattr(self, '_initial_draw_done'):
            self._initial_draw_done = True
            QTimer.singleShot(0, self.draw)

    def _initialize_parameters(self):
        self.version = "1.0"
        self.lattice_params = {'a': "5.27", 'b': "5.27", 'c': "11.26", 'alpha': "90", 'beta': "90", 'gamma': "120"}
        self.crystal_structure = {'atoms': []}
        self.rotation_matrix = np.identity(3)
        self.a_star_base, self.b_star_base, self.c_star_base = np.zeros(3), np.zeros(3), np.zeros(3)
        self.a_star, self.b_star, self.c_star = np.zeros(3), np.zeros(3), np.zeros(3)
        self.scaleX, self.scaleY = 1200, 400
        self.bg_image = None
        self.reflection_spots = []
        self.last_draw_scale = 1.0
        
    def _setup_ui(self):
        self.setWindowTitle(f"Laue Backscattering Simulator")
        self.setGeometry(100, 100, 1600, 900)
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        top_level_layout = QVBoxLayout(self.central_widget)
        top_level_layout.setContentsMargins(10,10,10,10); top_level_layout.setSpacing(10)
        
        main_content_layout = QHBoxLayout(); main_content_layout.setSpacing(10)
        left_panel = self._create_left_panel(); center_panel = self._create_center_panel(); right_panel = self._create_right_panel()
        left_panel.setFixedWidth(320); right_panel.setFixedWidth(320)
        main_content_layout.addWidget(left_panel); main_content_layout.addWidget(center_panel, 1); main_content_layout.addWidget(right_panel)

        top_level_layout.addLayout(main_content_layout, 1)
        top_level_layout.addWidget(self._create_footer())

    def _create_left_panel(self):
        panel = QWidget(); layout = QVBoxLayout(panel); layout.setSpacing(6)
        layout.addWidget(self._create_crystal_and_source_group()); layout.addWidget(self._create_observed_pattern_group()); layout.addWidget(self._create_simulation_params_group()); layout.addStretch()
        return panel

    def _create_center_panel(self):
        panel = QFrame(); panel.setObjectName("CenterPanel"); panel.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(panel); layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self._create_detector_map_group(), 1)
        return panel
        
    def _create_right_panel(self):
        panel = QWidget(); layout = QVBoxLayout(panel); layout.setSpacing(6)
        layout.addWidget(self._create_sample_orientation_group()); layout.addWidget(self._create_crystal_rotations_group()); layout.addWidget(self._create_orientation_viewer_group()); layout.addStretch()
        return panel

    def _create_crystal_and_source_group(self):
        group_box = QGroupBox("Crystal & Source"); layout = QVBoxLayout(group_box); layout.setSpacing(5)
        btn_crystal = QPushButton("Set Crystal Structure"); btn_crystal.clicked.connect(self.open_crystal_input_dialog); layout.addWidget(btn_crystal)
        source_layout = QGridLayout(); source_layout.setSpacing(5)
        self.source_combo = QComboBox(); self.source_combo.addItems(["Copper (Cu)", "Tungsten (W)", "Molybdenum (Mo)", "Manual Input"]); self.source_combo.view().setItemDelegate(HoverDelegate(self)); self.source_combo.currentTextChanged.connect(self._on_source_target_changed)
        self.voltage_input = QLineEdit("30.0")
        self.calc_lambda_button = QPushButton("Calculate λ_min"); self.calc_lambda_button.clicked.connect(self._calculate_lambda_min_from_voltage)
        source_layout.addWidget(QLabel("Source Target:"), 0, 0); source_layout.addWidget(self.source_combo, 0, 1); source_layout.addWidget(QLabel("Voltage (kV):"), 1, 0); source_layout.addWidget(self.voltage_input, 1, 1); source_layout.addWidget(self.calc_lambda_button, 2, 0, 1, 2); layout.addLayout(source_layout)
        self.lambda_slider = QSlider(Qt.Horizontal); self.lambda_slider.setRange(10, 100); self.lambda_slider.setValue(70)
        self.qmax_slider = QSlider(Qt.Horizontal); self.qmax_slider.setRange(0, 2500); self.qmax_slider.setValue(1500)
        self.lambda_slider.valueChanged.connect(self.draw); self.qmax_slider.valueChanged.connect(self.draw)
        slider_layout = QGridLayout(); slider_layout.addWidget(QLabel("λ_min (Å):"), 0, 0); slider_layout.addWidget(self.lambda_slider, 0, 1); slider_layout.addWidget(QLabel("Q_max (Å⁻¹):"), 1, 0); slider_layout.addWidget(self.qmax_slider, 1, 1); layout.addLayout(slider_layout)
        self._on_source_target_changed(self.source_combo.currentText())
        return group_box

    def _create_observed_pattern_group(self):
        group_box = QGroupBox("Observed Laue Pattern"); layout = QHBoxLayout(group_box)
        open_file_button = QPushButton("Choose File"); remove_file_button = QPushButton("Remove"); open_file_button.clicked.connect(self.open_file_dialog); remove_file_button.clicked.connect(self.remove_file)
        layout.addWidget(open_file_button); layout.addWidget(remove_file_button); return group_box

    def _create_simulation_params_group(self):
        group_box = QGroupBox("Simulation Parameters"); layout = QGridLayout(group_box); layout.setSpacing(5)
        self.lsd_spinbox = QDoubleSpinBox(); self.lsd_spinbox.setRange(1, 1000); self.lsd_spinbox.setValue(40.0)
        self.det_height_spinbox = QDoubleSpinBox(); self.det_height_spinbox.setRange(1, 1000); self.det_height_spinbox.setValue(80.0)
        self.x_offset_spinbox = QDoubleSpinBox(); self.x_offset_spinbox.setRange(-2000, 2000); self.x_offset_spinbox.setValue(0.0)
        self.y_offset_spinbox = QDoubleSpinBox(); self.y_offset_spinbox.setRange(-2000, 2000); self.y_offset_spinbox.setValue(0.0)
        self.lsd_spinbox.valueChanged.connect(self.draw); self.det_height_spinbox.valueChanged.connect(self.draw); self.x_offset_spinbox.valueChanged.connect(self.draw); self.y_offset_spinbox.valueChanged.connect(self.draw)
        layout.addWidget(QLabel("L_sd (mm):"), 0, 0); layout.addWidget(self.lsd_spinbox, 0, 1); layout.addWidget(QLabel("Det. Height (mm):"), 1, 0); layout.addWidget(self.det_height_spinbox, 1, 1); layout.addWidget(QLabel("Offset X (px):"), 2, 0); layout.addWidget(self.x_offset_spinbox, 2, 1); layout.addWidget(QLabel("Offset Y (px):"), 3, 0); layout.addWidget(self.y_offset_spinbox, 3, 1)
        return group_box

    def _create_sample_orientation_group(self):
        group_box = QGroupBox("Sample Orientation"); layout = QVBoxLayout(group_box); layout.setSpacing(5)
        self.u_inputs = [QLineEdit("1"), QLineEdit("0"), QLineEdit("0")]; self.v_inputs = [QLineEdit("0"), QLineEdit("1"), QLineEdit("0")]
        grid_layout = QGridLayout()
        grid_layout.addWidget(QLabel("<b>u</b> = "), 0, 0); grid_layout.addWidget(self.u_inputs[0], 0, 1); grid_layout.addWidget(self.u_inputs[1], 0, 2); grid_layout.addWidget(self.u_inputs[2], 0, 3)
        grid_layout.addWidget(QLabel("<b>v</b> = "), 1, 0); grid_layout.addWidget(self.v_inputs[0], 1, 1); grid_layout.addWidget(self.v_inputs[1], 1, 2); grid_layout.addWidget(self.v_inputs[2], 1, 3)
        btn_set_orientation = QPushButton("Set Orientation"); btn_set_orientation.clicked.connect(self.reset_orientation_and_draw)
        layout.addLayout(grid_layout); layout.addWidget(btn_set_orientation); return group_box

    def _create_crystal_rotations_group(self):
        group_box = QGroupBox("Crystal Rotations"); layout = QGridLayout(group_box); layout.setSpacing(5)
        btn_rx_neg = QPushButton("X-"); btn_rx_pos = QPushButton("X+"); btn_ry_neg = QPushButton("Y-"); btn_ry_pos = QPushButton("Y+"); btn_rz_neg = QPushButton("Z-"); btn_rz_pos = QPushButton("Z+")
        btn_rx_neg.clicked.connect(lambda: self.rot_and_draw('rot_x_minus')); btn_rx_pos.clicked.connect(lambda: self.rot_and_draw('rot_x_plus')); btn_ry_neg.clicked.connect(lambda: self.rot_and_draw('rot_y_minus')); btn_ry_pos.clicked.connect(lambda: self.rot_and_draw('rot_y_plus')); btn_rz_neg.clicked.connect(lambda: self.rot_and_draw('rot_z_minus')); btn_rz_pos.clicked.connect(lambda: self.rot_and_draw('rot_z_plus'))
        self.rot_step_spinbox = QDoubleSpinBox(); self.rot_step_spinbox.setRange(0.01, 90.0); self.rot_step_spinbox.setValue(0.1); self.rot_step_spinbox.setDecimals(2); self.rot_step_spinbox.setSingleStep(0.1)
        layout.addWidget(btn_rx_neg, 0, 0); layout.addWidget(btn_rx_pos, 0, 1); layout.addWidget(btn_ry_neg, 1, 0); layout.addWidget(btn_ry_pos, 1, 1); layout.addWidget(btn_rz_neg, 2, 0); layout.addWidget(btn_rz_pos, 2, 1)
        layout.addWidget(QLabel("Step (deg):"), 3, 0); layout.addWidget(self.rot_step_spinbox, 3, 1); return group_box
    
    def _create_header(self): return QHBoxLayout()
    def _create_detector_map_group(self): self.detector_map_label = DetectorMapLabel(self); self.detector_map_label.setMinimumSize(600, 400); self.detector_map_label.setAlignment(Qt.AlignCenter); return self.detector_map_label

    def _create_orientation_viewer_group(self):
        group_box = QGroupBox("3D Orientation Viewer"); group_box.setCheckable(True)
        layout = QVBoxLayout(group_box); self.mpl_canvas = MplCanvas(self); layout.addWidget(self.mpl_canvas)
        self.cam_theta_slider = QSlider(Qt.Horizontal); self.cam_theta_slider.setRange(0, 90); self.cam_theta_slider.setValue(45)
        self.cam_phi_slider = QSlider(Qt.Horizontal); self.cam_phi_slider.setRange(-90, 90); self.cam_phi_slider.setValue(-30)
        self.cam_theta_slider.valueChanged.connect(self._update_3d_camera); self.cam_phi_slider.valueChanged.connect(self._update_3d_camera)
        group_box.toggled.connect(self.mpl_canvas.setVisible); group_box.toggled.connect(self.cam_theta_slider.setVisible); group_box.toggled.connect(self.cam_phi_slider.setVisible)
        layout.addWidget(self.cam_theta_slider); layout.addWidget(self.cam_phi_slider); return group_box

    def _create_footer(self):
        footer_text = f'© 2025 Laue Backscattering Simulator. All rights reserved. (v{self.version})'
        footer_label = QLabel(footer_text); footer_label.setAlignment(Qt.AlignCenter); return footer_label
    
    @staticmethod
    def set_app_stylesheet(app):
        app.setStyleSheet("""
            QMainWindow, QDialog { background-color: #ffffff; }
            QWidget { font-size: 12px; }
            QGroupBox { font-size: 12px; font-weight: bold; border: 1px solid #e0e0e0; border-radius: 5px; margin-top: 6px; padding: 6px; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 3px; margin-left: 8px; background-color: #ffffff; }
            #CenterPanel { border: 1px solid #dcdcdc; border-radius: 4px; }
            QPushButton { font-size: 12px; padding: 5px 10px; min-width: 70px; border: 1px solid #cccccc; border-radius: 4px; background-color: #f0f0f0; }
            QPushButton:hover { background-color: #e0e0e0; border-color: #bbbbbb; }
            QPushButton:pressed { background-color: #d0d0d0; border-style: inset; }
            QDialogButtonBox QPushButton { padding: 6px 20px; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox { font-size: 12px; padding: 4px; border: 1px solid #dcdcdc; border-radius: 4px; background-color: white; }
            QLineEdit:read-only { background-color: #f0f0f0; color: #777; }
            QSpinBox::up-button, QDoubleSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::down-button { width: 18px; }
            QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected { background-color: #cccccc; color: #000000; }
            QLabel { font-size: 12px; }
            QTableWidget { border: 1px solid #e0e0e0; gridline-color: #e0e0e0; }
            QHeaderView::section { background-color: #f8f8f8; padding: 4px; border: 1px solid #e0e0e0; font-weight: bold; }
            QSlider::groove:horizontal { border: 1px solid #bbb; background: white; height: 6px; border-radius: 3px; }
            QSlider::handle:horizontal { background: #555; border: 1px solid #555; width: 14px; margin: -4px 0; border-radius: 7px; }
        """)

    # --- Other methods from here ---
    def _on_source_target_changed(self, text):
        is_manual = (text == "Manual Input"); self.voltage_input.setEnabled(not is_manual); self.calc_lambda_button.setEnabled(not is_manual)
    def _update_3d_camera(self):
        if self.mpl_canvas.axes: self.mpl_canvas.axes.view_init(elev=self.cam_theta_slider.value(), azim=self.cam_phi_slider.value()); self.mpl_canvas.draw_idle()
    def open_crystal_input_dialog(self):
        """保持している結晶構造入力ダイアログに現在の値を設定して表示する"""
        current_params = self.lattice_params.copy()
        current_params['atoms'] = self.crystal_structure.get('atoms', [])

        self.crystal_dialog.populate_data(current_params)
        self.crystal_dialog.show()
    def _calculate_lambda_min_from_voltage(self):
        try:
            voltage_kv = float(self.voltage_input.text());
            if voltage_kv <= 0: return
            lambda_min = 12.398 / voltage_kv; slider_value = int(np.clip(lambda_min, 0.1, 1.0) * 100); self.lambda_slider.setValue(slider_value)
        except ValueError: print("Invalid input for voltage.")
    def draw(self): self.set_lattice(); self.draw_det_map(); self.draw_ori_viewer()
    def reset_orientation_and_draw(self): self.rotation_matrix = np.identity(3); self.draw()
    def rot_and_draw(self, rot_ax_dir):
        angle_deg = self.rot_step_spinbox.value(); xyz = 0
        if 'x' in rot_ax_dir: xyz = 0
        elif 'y' in rot_ax_dir: xyz = 1
        else: xyz = 2
        angle = np.deg2rad(angle_deg if 'plus' in rot_ax_dir else -angle_deg)
        self.xyz_rotation(xyz, angle); self.draw_det_map(); self.draw_ori_viewer()
    def xyz_rotation(self, xyz, angle):
        c, s = np.cos(angle), np.sin(angle); step_rotation_matrix = np.identity(3); ax1, ax2 = (xyz + 1) % 3, (xyz + 2) % 3
        step_rotation_matrix[ax1, ax1] = c; step_rotation_matrix[ax1, ax2] = -s; step_rotation_matrix[ax2, ax1] = s; step_rotation_matrix[ax2, ax2] = c
        self.rotation_matrix = step_rotation_matrix @ self.rotation_matrix; self._apply_rotation()
    def _apply_rotation(self):
        self.a_star = self.rotation_matrix @ self.a_star_base; self.b_star = self.rotation_matrix @ self.b_star_base; self.c_star = self.rotation_matrix @ self.c_star_base
    def set_lattice(self):
        try:
            a=float(self.lattice_params['a']); b=float(self.lattice_params['b']); c=float(self.lattice_params['c']); alpha=np.deg2rad(float(self.lattice_params['alpha'])); beta=np.deg2rad(float(self.lattice_params['beta'])); gamma=np.deg2rad(float(self.lattice_params['gamma']))
            u_text = [inp.text() for inp in self.u_inputs]; v_text = [inp.text() for inp in self.v_inputs]; u=np.array([float(val) for val in u_text]); v=np.array([float(val) for val in v_text])
            cos_a, cos_b, cos_g, sin_g = np.cos(alpha), np.cos(beta), np.cos(gamma), np.sin(gamma)
            if abs(sin_g) < 1e-9 or np.sin(beta)**2 - ((cos_a - cos_g * cos_b) / (sin_g if sin_g!=0 else 1))**2 < 0: self.a_star_base, self.b_star_base, self.c_star_base = np.zeros(3),np.zeros(3),np.zeros(3); self._apply_rotation(); return
            DD = (cos_a - cos_g * cos_b) / sin_g; PP = np.sqrt(np.sin(beta)**2 - DD**2)
            if abs(PP) < 1e-9: self.a_star_base, self.b_star_base, self.c_star_base = np.zeros(3),np.zeros(3),np.zeros(3); self._apply_rotation(); return
            ux = np.array([2*np.pi*u[0]/a, 2*np.pi*(-u[0]/a/np.tan(gamma) + u[1]/b/sin_g if abs(sin_g)>1e-9 and abs(np.tan(gamma))>1e-9 else 0), 2*np.pi*(u[0]/a*(DD/np.tan(gamma)-cos_b) - u[1]/b*DD/sin_g + u[2]/c)/PP if abs(sin_g)>1e-9 and abs(np.tan(gamma))>1e-9 else 0])
            vx = np.array([2*np.pi*v[0]/a, 2*np.pi*(-v[0]/a/np.tan(gamma) + v[1]/b/sin_g if abs(sin_g)>1e-9 and abs(np.tan(gamma))>1e-9 else 0), 2*np.pi*(v[0]/a*(DD/np.tan(gamma)-cos_b) - v[1]/b*DD/sin_g + v[2]/c)/PP if abs(sin_g)>1e-9 and abs(np.tan(gamma))>1e-9 else 0])
            uy2uz2 = ux[1]**2 + ux[2]**2; Uabs = np.linalg.norm(ux)
            if Uabs < 1e-9: self.a_star_base, self.b_star_base, self.c_star_base = np.zeros(3),np.zeros(3),np.zeros(3); self._apply_rotation(); return
            if uy2uz2 < 1e-9: Rvy, Rvz = vx[1], vx[2]
            else: Rvy = (-vx[0]*ux[1] + (vx[1]*(ux[0]*ux[1]**2 + Uabs*ux[2]**2) + vx[2]*ux[1]*ux[2]*(ux[0]-Uabs))/uy2uz2)/Uabs; Rvz = (-vx[0]*ux[2] + (vx[2]*(ux[0]*ux[2]**2 + Uabs*ux[1]**2) + vx[1]*ux[2]*ux[1]*(ux[0]-Uabs))/uy2uz2)/Uabs
            R_norm = np.sqrt(Rvy**2 + Rvz**2); cosphi, sinphi = (Rvy/R_norm, Rvz/R_norm) if R_norm > 1e-9 else (1, 0)
            Rot = np.zeros((3, 3)); Rot[0,:] = ux / Uabs
            if uy2uz2 > 1e-9:
                Rot[1,0]=-(ux[1]*cosphi+ux[2]*sinphi)/Uabs; Rot[1,1]=(ux[2]*(ux[2]*cosphi-ux[1]*sinphi)+ux[0]*ux[1]*(ux[1]*cosphi+ux[2]*sinphi)/Uabs)/uy2uz2; Rot[1,2]=(ux[1]*(ux[1]*sinphi-ux[2]*cosphi)+ux[0]*ux[2]*(ux[2]*sinphi+ux[1]*cosphi)/Uabs)/uy2uz2
                Rot[2,0]=(ux[1]*sinphi-ux[2]*cosphi)/Uabs; Rot[2,1]=(-ux[2]*(ux[1]*cosphi+ux[2]*sinphi)+ux[0]*ux[1]*(ux[2]*cosphi-ux[1]*sinphi)/Uabs)/uy2uz2; Rot[2,2]=(ux[1]*(ux[1]*cosphi+ux[2]*sinphi)+ux[0]*ux[2]*(ux[2]*cosphi-ux[1]*sinphi)/Uabs)/uy2uz2
            a_unit = Rot[:,0]; b_unit = Rot[:,0]*cos_g + Rot[:,1]*sin_g; c_unit = Rot[:,0]*cos_b + Rot[:,1]*DD + Rot[:,2]*PP
            V_inv = 2.0*np.pi/(a*b*c*PP*sin_g) if abs(a*b*c*PP*sin_g)>1e-9 else 0
            self.a_star_base = V_inv*b*c*np.cross(b_unit,c_unit); self.b_star_base=V_inv*c*a*np.cross(c_unit,a_unit); self.c_star_base=V_inv*a*b*np.cross(a_unit,b_unit)
            self._apply_rotation()
        except (ValueError, ZeroDivisionError) as e: print(f"Error in set_lattice: {e}")
    def draw_det_map(self):
        self.reflection_spots.clear(); label_size = self.detector_map_label.size();
        if not label_size.isValid() or np.linalg.norm(self.a_star) < 1e-9: canvas = QPixmap(label_size); canvas.fill(Qt.transparent); self.detector_map_label.setPixmap(canvas); return
        canvas = QPixmap(label_size); canvas.fill(Qt.transparent); painter = QPainter(canvas)
        draw_scale = min(label_size.width()/self.scaleX, label_size.height()/self.scaleY); self.last_draw_scale = draw_scale
        draw_width = self.scaleX*draw_scale; draw_height = self.scaleY*draw_scale
        offset_x = (label_size.width()-draw_width)/2; offset_y = (label_size.height()-draw_height)/2; center_x = label_size.width()/2; center_y = label_size.height()/2
        if self.bg_image: painter.drawPixmap(QRectF(offset_x,offset_y,draw_width,draw_height), self.bg_image, QRectF(self.bg_image.rect()))
        lambda_min = self.lambda_slider.value()/100.0; q_max = self.qmax_slider.value()/100.0
        as_len=np.linalg.norm(self.a_star); bs_len=np.linalg.norm(self.b_star); cs_len=np.linalg.norm(self.c_star)
        Hmax=int(np.floor(q_max/as_len)) if as_len>1e-6 else 0; Kmax=int(np.floor(q_max/bs_len)) if bs_len>1e-6 else 0; Lmax=int(np.floor(q_max/cs_len)) if cs_len>1e-6 else 0
        h_vals = np.arange(-Hmax, Hmax+1); k_vals = np.arange(-Kmax, Kmax+1); l_vals = np.arange(-Lmax, Lmax+1)
        H, K, L = np.meshgrid(h_vals, k_vals, l_vals, indexing='ij')
        structure_factor_mask = self._calculate_structure_factor_grid(H, K, L)
        allowed_reflections = np.stack([H[structure_factor_mask], K[structure_factor_mask], L[structure_factor_mask]], axis=-1)
        if allowed_reflections.shape[0] == 0: painter.end(); self.detector_map_label.setPixmap(canvas); return
        Ghkl = allowed_reflections @ np.vstack([self.a_star, self.b_star, self.c_star]); G_sq = np.sum(Ghkl**2, axis=1); G_x = Ghkl[:, 0]
        bragg_mask = (G_x < -1e-6) & (G_sq > 1e-6)
        Ghkl, G_sq, G_x, allowed_reflections = Ghkl[bragg_mask], G_sq[bragg_mask], G_x[bragg_mask], allowed_reflections[bragg_mask]
        if G_x.shape[0] == 0: painter.end(); self.detector_map_label.setPixmap(canvas); return
        ki = -0.5 * G_sq / G_x; lam = 2 * np.pi / ki
        lambda_mask = (lam > lambda_min) & (G_sq < q_max**2)
        Ghkl, ki, allowed_reflections = Ghkl[lambda_mask], ki[lambda_mask], allowed_reflections[lambda_mask]
        if Ghkl.shape[0] == 0: painter.end(); self.detector_map_label.setPixmap(canvas); return
        kf = Ghkl + np.array([ki, np.zeros_like(ki), np.zeros_like(ki)]).T
        backscatter_mask = kf[:, 0] < 0; kf_final = kf[backscatter_mask]; final_reflections = allowed_reflections[backscatter_mask]
        if kf_final.shape[0] == 0: painter.end(); self.detector_map_label.setPixmap(canvas); return
        lsd=self.lsd_spinbox.value(); det_height=self.det_height_spinbox.value(); x0_ofst=self.x_offset_spinbox.value(); y0_ofst=self.y_offset_spinbox.value()
        mm2pixel = self.scaleY / det_height if det_height > 1e-6 else 0
        PosX_orig = -kf_final[:, 1] / kf_final[:, 0] * lsd * mm2pixel + self.scaleX / 2 + x0_ofst; PosY_orig = kf_final[:, 2] / kf_final[:, 0] * lsd * mm2pixel + self.scaleY / 2 - y0_ofst
        PosX = (PosX_orig - self.scaleX / 2) * draw_scale + center_x; PosY = (PosY_orig - self.scaleY / 2) * draw_scale + center_y
        painter.setPen(QPen(QColor(255, 0, 0), 1.5)); painter.setBrush(QColor(255, 0, 0, 80)); radius = 5
        for i in range(len(PosX)):
            px, py = PosX[i], PosY[i]; painter.drawEllipse(QPointF(px, py), radius, radius)
            h,k,l = -final_reflections[i,0], -final_reflections[i,1], -final_reflections[i,2]
            spot_rect = QRectF(px-radius, py-radius, radius*2, radius*2); self.reflection_spots.append({'rect': spot_rect, 'hkl': (h,k,l)})
        painter.end(); self.detector_map_label.setPixmap(canvas)
    def _calculate_structure_factor_grid(self, h, k, l):
        atoms = self.crystal_structure.get('atoms', []);
        if not atoms: return ~((h == 0) & (k == 0) & (l == 0))
        F_hkl = np.zeros_like(h, dtype=np.complex128)
        for atom in atoms:
            f = ELEMENT_Z.get(atom['symbol'], 0)
            phase = 2 * np.pi * (h * atom['x'] + k * atom['y'] + l * atom['z']); F_hkl += f * np.exp(1j * phase)
        return np.abs(F_hkl) >= 1e-4
    def open_file_dialog(self):
        fileName, _ = QFileDialog.getOpenFileName(self, "Open Laue Picture", "", "Image Files (*.png *.jpg *.jpeg *.bmp)")
        if fileName:
            self.bg_image = QPixmap(fileName)
            if self.bg_image.isNull(): self.bg_image = None; print(f"Error: Failed to load image: {fileName}"); return
            self.scaleX, self.scaleY = self.bg_image.width(), self.bg_image.height(); self.draw()
    def remove_file(self): self.bg_image = None; self.scaleX, self.scaleY = 1200, 400; self.draw()
    def draw_ori_viewer(self): self.mpl_canvas.plot(self)
    def resizeEvent(self, event): super().resizeEvent(event); self.draw()
    def _update_crystal_data(self, data):
        """CrystalInputDialogから送られてきたデータで状態を更新し、再描画する"""
        if data:
            self.crystal_structure['atoms'] = data['atoms']
            self.lattice_params = {k: v for k, v in data.items() if k != 'atoms'}
            self.draw()