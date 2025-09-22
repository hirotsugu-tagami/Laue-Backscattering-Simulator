import numpy as np
from PyQt5.QtWidgets import QLabel, QToolTip, QStyle, QStyledItemDelegate
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

class DetectorMapLabel(QLabel):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.setMouseTracking(True)
        self.dragging = False
        self.drag_start_pos = None
        self.drag_start_offset = None
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_start_pos = event.pos()
            self.drag_start_offset = (self.parent_window.x_offset_spinbox.value(), self.parent_window.y_offset_spinbox.value())
            self.setCursor(Qt.ClosedHandCursor)
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self.drag_start_offset = None
            self.unsetCursor()
    def mouseMoveEvent(self, event):
        if self.dragging:
            delta = event.pos() - self.drag_start_pos
            scale = self.parent_window.last_draw_scale
            if scale == 0: return
            new_x = self.drag_start_offset[0] + delta.x() / scale
            new_y = self.drag_start_offset[1] - delta.y() / scale
            self.parent_window.x_offset_spinbox.setValue(new_x)
            self.parent_window.y_offset_spinbox.setValue(new_y)
        else:
            for spot in self.parent_window.reflection_spots:
                if spot['rect'].contains(event.pos()):
                    hkl = spot['hkl']
                    QToolTip.showText(event.globalPos(), f"({hkl[0]} {hkl[1]} {hkl[2]})")
                    return
            QToolTip.hideText()
    def leaveEvent(self, event):
        QToolTip.hideText()

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None):
        self.fig = Figure(figsize=(5, 4), dpi=100)
        self.fig.patch.set_facecolor('#ffffff')
        self.axes = self.fig.add_subplot(111, projection='3d')
        super(MplCanvas, self).__init__(self.fig)
    def plot(self, main_window):
        self.axes.cla()
        arrow_scale = 15; origin = [0, 0, 0]
        vectors = {'a*': (main_window.a_star, 'r'), 'b*': (main_window.b_star, 'g'), 'c*': (main_window.c_star, 'b')}
        max_lim = 0
        for name, (vec, color) in vectors.items():
            if np.linalg.norm(vec) > 1e-6:
                self.axes.quiver(origin[0],origin[1],origin[2],vec[0],vec[2],-vec[1],length=np.linalg.norm(vec)*arrow_scale,color=color,normalize=True)
                max_lim = max(max_lim, np.linalg.norm(vec))
        ki_len = main_window.lsd_spinbox.value() / 10
        self.axes.quiver(-ki_len, 0, 0, ki_len, 0, 0, color='orange', arrow_length_ratio=0.2)
        lim = max_lim * arrow_scale * 0.75 if max_lim > 0 else 10
        self.axes.set_xlim([-lim, lim]); self.axes.set_ylim([-lim, lim]); self.axes.set_zlim([-lim, lim])
        self.axes.set_xlabel("X"); self.axes.set_ylabel("Z"); self.axes.set_zlabel("Y")
        self.axes.set_title("Reciprocal Lattice")
        self.axes.view_init(elev=main_window.cam_theta_slider.value(), azim=main_window.cam_phi_slider.value())
        self.draw_idle()

class HoverDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        if option.state & QStyle.State_MouseOver or option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, QColor("#cccccc"))
            painter.setPen(QColor("#000000"))
        text = index.data(Qt.DisplayRole)
        painter.drawText(option.rect.adjusted(5, 0, 0, 0), Qt.AlignVCenter, text)