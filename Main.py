import os
import sys
import PyQt5

os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = os.path.join(
    os.path.dirname(PyQt5.__file__), "Qt5", "plugins", "platforms"
)

from PyQt5.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QSlider, QLabel, QDoubleSpinBox, QPushButton, QComboBox,
    QCheckBox, QMessageBox, QFrame
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter, QColor, QLinearGradient, QFont, QPen

from Body import Body
from AboutWindow import AboutWindow
from GraphWindow import GraphWindow


MATERIALS = {
    "Custom": None,
    "Copper": 385.0,
    "Aluminum": 897.0,
    "Iron": 449.0,
    "Glass": 840.0,
    "Wood": 1700.0,
    "Water": 4184.0,
}


def temp_to_qcolor(temp):
    ratio = max(0.0, min(1.0, temp / 200.0))
    red = 255
    green_blue = int(250 - ratio * 225)
    return QColor(red, green_blue, green_blue)


class ThermalBlockWidget(QWidget):
    def __init__(self, label_text):
        super().__init__()
        self.label_text = label_text
        self.temperature = 0.0
        self.heater_power = 0.0
        self.setMinimumSize(150, 195)

    def set_state(self, temperature, heater_power=0.0):
        self.temperature = temperature
        self.heater_power = heater_power
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(4, 4, -4, -4)
        base_color = temp_to_qcolor(self.temperature)

        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, base_color.lighter(112))
        grad.setColorAt(1.0, base_color.darker(118))

        painter.setBrush(grad)
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawRoundedRect(rect, 14, 14)

        text_color = QColor("#0f172a") if self.temperature < 115 else QColor("#ffffff")
        painter.setPen(text_color)
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.drawText(rect.adjusted(0, 12, 0, 0), Qt.AlignTop | Qt.AlignHCenter, self.label_text)

        painter.setFont(QFont("Segoe UI", 16, QFont.Bold))
        painter.drawText(rect, Qt.AlignCenter, f"{self.temperature:.1f} °C")

        if abs(self.heater_power) > 0.01:
            badge_text = f"{self.heater_power:+.0f} W"
            badge_color = QColor("#f97316") if self.heater_power > 0 else QColor("#0284c7")
            badge_rect = rect.adjusted(26, rect.height() - 34, -26, -10)
            painter.setBrush(badge_color)
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(badge_rect, 6, 6)
            painter.setPen(QColor("#ffffff"))
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.drawText(badge_rect, Qt.AlignCenter, badge_text)


class ThermalBridgeWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.left_temp = 200.0
        self.right_temp = 0.0
        self.flux = 0.0
        self.phase = 0.0
        self.setMinimumSize(190, 74)

    def update_bridge(self, left_temp, right_temp, flux, advance_phase=False):
        self.left_temp = left_temp
        self.right_temp = right_temp
        self.flux = flux
        if advance_phase and abs(flux) > 0.05:
            speed = min(6.0, max(0.8, abs(flux) / 40.0))
            direction = 1.0 if flux > 0 else -1.0
            self.phase = (self.phase + direction * speed) % 24.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        bar_h = 26
        bar_y = (h - bar_h) // 2

        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0.0, temp_to_qcolor(self.left_temp))
        grad.setColorAt(1.0, temp_to_qcolor(self.right_temp))

        painter.setBrush(grad)
        painter.setPen(QPen(QColor("#475569"), 2))
        painter.drawRoundedRect(4, bar_y, w - 8, bar_h, 8, 8)

        if abs(self.flux) > 0.05:
            painter.setPen(QPen(QColor("#0f172a"), 2))
            step = 24
            start_x = int(self.phase)
            for x in range(start_x, w - 12, step):
                if x < 12:
                    continue
                cy = h // 2
                if self.flux > 0:
                    painter.drawLine(x - 5, cy - 4, x + 3, cy)
                    painter.drawLine(x - 5, cy + 4, x + 3, cy)
                else:
                    painter.drawLine(x + 5, cy - 4, x - 3, cy)
                    painter.drawLine(x + 5, cy + 4, x - 3, cy)

        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        arrow = "→" if self.flux > 0.05 else ("←" if self.flux < -0.05 else "•")
        painter.drawText(0, 2, w, 18, Qt.AlignCenter, f"HEAT FLUX: {abs(self.flux):.2f} W {arrow}")


class HeatTransfer(QWidget):
    def __init__(self):
        super().__init__()
        self.about_window = AboutWindow("https://github.com/shalev777/Heat-Conduction-Simulation")
        self.graph_window = GraphWindow(self)

        self.body1 = None
        self.body2 = None
        self.dt = 0.05
        self.elapsed_time = 0.0

        self.time_history = []
        self.body1_temp_history = []
        self.body2_temp_history = []

        self.timer = QTimer(self)
        self.timer.setInterval(int(self.dt * 1000))
        self.timer.timeout.connect(self.timer_method)

        self.setWindowTitle("Heat Conduction Lab")
        self.resize(940, 560)
        self.load_stylesheet()
        self.setupUI()
        self.left_temperature_changed()
        self.right_temperature_changed()

    def load_stylesheet(self):
        qss_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.qss")
        if os.path.exists(qss_path):
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    def setupUI(self):
        root_layout = QVBoxLayout()
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(14)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(14)

        # Left Body Card
        left_card = QFrame()
        left_card.setObjectName("Card")
        left_col = QVBoxLayout(left_card)
        left_col.setContentsMargins(16, 16, 16, 16)
        left_col.setSpacing(12)

        left_header = QLabel("BODY 1 — LEFT")
        left_header.setObjectName("SectionTitle")
        left_header.setAlignment(Qt.AlignCenter)
        left_col.addWidget(left_header)

        left_visual = QHBoxLayout()
        left_visual.setSpacing(12)

        self.left_slider = QSlider(Qt.Vertical)
        self.left_slider.setRange(0, 2000)
        self.left_slider.setValue(2000)
        self.left_slider.valueChanged.connect(self.left_temperature_changed)
        left_visual.addWidget(self.left_slider)

        self.left_block = ThermalBlockWidget("BODY 1")
        left_visual.addWidget(self.left_block, stretch=1)
        left_col.addLayout(left_visual)

        left_form = QGridLayout()
        left_form.setSpacing(8)
        left_form.addWidget(QLabel("Temp."), 0, 0)
        self.left_temp_display = QDoubleSpinBox()
        self.left_temp_display.setRange(0.0, 200.0)
        self.left_temp_display.setDecimals(1)
        self.left_temp_display.setSuffix(" °C")
        self.left_temp_display.setReadOnly(True)
        self.left_temp_display.setButtonSymbols(QDoubleSpinBox.NoButtons)
        left_form.addWidget(self.left_temp_display, 0, 1)

        left_form.addWidget(QLabel("Mass"), 1, 0)
        self.left_mass_input = QDoubleSpinBox()
        self.left_mass_input.setRange(0.01, 10000.0)
        self.left_mass_input.setDecimals(2)
        self.left_mass_input.setSuffix(" kg")
        self.left_mass_input.setValue(10.0)
        left_form.addWidget(self.left_mass_input, 1, 1)

        left_form.addWidget(QLabel("H. Cap."), 2, 0)
        self.left_hcap_input = QDoubleSpinBox()
        self.left_hcap_input.setRange(0.01, 10000.0)
        self.left_hcap_input.setDecimals(2)
        self.left_hcap_input.setSuffix(" J/kg°C")
        self.left_hcap_input.setValue(0.40)
        left_form.addWidget(self.left_hcap_input, 2, 1)

        left_form.addWidget(QLabel("Material"), 3, 0)
        self.left_mat_combo = QComboBox()
        self.left_mat_combo.addItems(list(MATERIALS.keys()))
        self.left_mat_combo.currentTextChanged.connect(self.on_left_material_changed)
        left_form.addWidget(self.left_mat_combo, 3, 1)

        left_form.addWidget(QLabel("Heater"), 4, 0)
        self.left_power_input = QDoubleSpinBox()
        self.left_power_input.setRange(-500.0, 500.0)
        self.left_power_input.setDecimals(1)
        self.left_power_input.setSuffix(" W")
        self.left_power_input.setValue(0.0)
        self.left_power_input.valueChanged.connect(self.left_temperature_changed)
        left_form.addWidget(self.left_power_input, 4, 1)

        left_col.addLayout(left_form)
        top_layout.addWidget(left_card, stretch=4)

        # Center Bridge & Control Column
        center_col = QVBoxLayout()
        center_col.setSpacing(12)

        bridge_card = QFrame()
        bridge_card.setObjectName("Card")
        bridge_layout = QVBoxLayout(bridge_card)
        bridge_layout.setContentsMargins(12, 14, 12, 14)
        bridge_layout.setSpacing(8)

        bridge_title = QLabel("THERMAL COUPLING")
        bridge_title.setObjectName("SectionTitle")
        bridge_title.setAlignment(Qt.AlignCenter)
        bridge_layout.addWidget(bridge_title)

        self.bridge_widget = ThermalBridgeWidget()
        bridge_layout.addWidget(self.bridge_widget)

        cond_label = QLabel("Conductivity (σ)")
        cond_label.setAlignment(Qt.AlignCenter)
        cond_label.setStyleSheet("color: #94a3b8; background: transparent;")
        bridge_layout.addWidget(cond_label)

        self.cond_input = QDoubleSpinBox()
        self.cond_input.setRange(0.01, 500.0)
        self.cond_input.setDecimals(2)
        self.cond_input.setSuffix(" J/s°C")
        self.cond_input.setValue(1.00)
        bridge_layout.addWidget(self.cond_input)

        center_col.addWidget(bridge_card)

        ctrl_card = QFrame()
        ctrl_card.setObjectName("Card")
        ctrl_layout = QVBoxLayout(ctrl_card)
        ctrl_layout.setContentsMargins(14, 14, 14, 14)
        ctrl_layout.setSpacing(10)

        ctrl_title = QLabel("SIMULATION CONTROL")
        ctrl_title.setObjectName("SectionTitle")
        ctrl_title.setAlignment(Qt.AlignCenter)
        ctrl_layout.addWidget(ctrl_title)

        self.time_label = QLabel("Elapsed: 0.0 s")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setStyleSheet("color: #38bdf8; font-weight: bold; background: transparent;")
        ctrl_layout.addWidget(self.time_label)

        self.start_stop_btn = QPushButton("Start")
        self.start_stop_btn.setObjectName("StartBtn")
        self.start_stop_btn.setCheckable(True)
        self.start_stop_btn.clicked.connect(self.start_stop_button_method)
        ctrl_layout.addWidget(self.start_stop_btn)

        self.graphs_btn = QPushButton("Graphs")
        self.graphs_btn.clicked.connect(self.open_graph_window)
        ctrl_layout.addWidget(self.graphs_btn)

        self.about_btn = QPushButton("About")
        self.about_btn.clicked.connect(self.open_about_window)
        ctrl_layout.addWidget(self.about_btn)

        self.auto_stop_cb = QCheckBox("Auto-stop at equilibrium")
        self.auto_stop_cb.setChecked(True)
        ctrl_layout.addWidget(self.auto_stop_cb)

        center_col.addWidget(ctrl_card)
        top_layout.addLayout(center_col, stretch=3)

        # Right Body Card
        right_card = QFrame()
        right_card.setObjectName("Card")
        right_col = QVBoxLayout(right_card)
        right_col.setContentsMargins(16, 16, 16, 16)
        right_col.setSpacing(12)

        right_header = QLabel("BODY 2 — RIGHT")
        right_header.setObjectName("SectionTitle")
        right_header.setAlignment(Qt.AlignCenter)
        right_col.addWidget(right_header)

        right_visual = QHBoxLayout()
        right_visual.setSpacing(12)

        self.right_block = ThermalBlockWidget("BODY 2")
        right_visual.addWidget(self.right_block, stretch=1)

        self.right_slider = QSlider(Qt.Vertical)
        self.right_slider.setRange(0, 2000)
        self.right_slider.setValue(0)
        self.right_slider.valueChanged.connect(self.right_temperature_changed)
        right_visual.addWidget(self.right_slider)

        right_col.addLayout(right_visual)

        right_form = QGridLayout()
        right_form.setSpacing(8)
        right_form.addWidget(QLabel("Temp."), 0, 0)
        self.right_temp_display = QDoubleSpinBox()
        self.right_temp_display.setRange(0.0, 200.0)
        self.right_temp_display.setDecimals(1)
        self.right_temp_display.setSuffix(" °C")
        self.right_temp_display.setReadOnly(True)
        self.right_temp_display.setButtonSymbols(QDoubleSpinBox.NoButtons)
        right_form.addWidget(self.right_temp_display, 0, 1)

        right_form.addWidget(QLabel("Mass"), 1, 0)
        self.right_mass_input = QDoubleSpinBox()
        self.right_mass_input.setRange(0.01, 10000.0)
        self.right_mass_input.setDecimals(2)
        self.right_mass_input.setSuffix(" kg")
        self.right_mass_input.setValue(10.0)
        right_form.addWidget(self.right_mass_input, 1, 1)

        right_form.addWidget(QLabel("H. Cap."), 2, 0)
        self.right_hcap_input = QDoubleSpinBox()
        self.right_hcap_input.setRange(0.01, 10000.0)
        self.right_hcap_input.setDecimals(2)
        self.right_hcap_input.setSuffix(" J/kg°C")
        self.right_hcap_input.setValue(0.40)
        right_form.addWidget(self.right_hcap_input, 2, 1)

        right_form.addWidget(QLabel("Material"), 3, 0)
        self.right_mat_combo = QComboBox()
        self.right_mat_combo.addItems(list(MATERIALS.keys()))
        self.right_mat_combo.currentTextChanged.connect(self.on_right_material_changed)
        right_form.addWidget(self.right_mat_combo, 3, 1)

        right_form.addWidget(QLabel("Heater"), 4, 0)
        self.right_power_input = QDoubleSpinBox()
        self.right_power_input.setRange(-500.0, 500.0)
        self.right_power_input.setDecimals(1)
        self.right_power_input.setSuffix(" W")
        self.right_power_input.setValue(0.0)
        self.right_power_input.valueChanged.connect(self.right_temperature_changed)
        right_form.addWidget(self.right_power_input, 4, 1)

        right_col.addLayout(right_form)
        top_layout.addWidget(right_card, stretch=4)

        root_layout.addLayout(top_layout)
        self.setLayout(root_layout)

    def on_left_material_changed(self, material_name):
        c_val = MATERIALS.get(material_name)
        if c_val is not None:
            self.left_hcap_input.setValue(c_val)

    def on_right_material_changed(self, material_name):
        c_val = MATERIALS.get(material_name)
        if c_val is not None:
            self.right_hcap_input.setValue(c_val)

    def sync_bridge_preview(self):
        t1 = self.left_slider.value() / 10.0
        t2 = self.right_slider.value() / 10.0
        flux = self.cond_input.value() * (t1 - t2)
        self.bridge_widget.update_bridge(t1, t2, flux, advance_phase=False)

    def left_temperature_changed(self):
        temp = self.left_slider.value() / 10.0
        self.left_temp_display.setValue(temp)
        self.left_block.set_state(temp, self.left_power_input.value())
        self.sync_bridge_preview()

    def right_temperature_changed(self):
        temp = self.right_slider.value() / 10.0
        self.right_temp_display.setValue(temp)
        self.right_block.set_state(temp, self.right_power_input.value())
        self.sync_bridge_preview()

    def set_inputs_enabled(self, enabled):
        for w in (
            self.left_slider, self.left_mass_input, self.left_hcap_input, self.left_mat_combo,
            self.right_slider, self.right_mass_input, self.right_hcap_input, self.right_mat_combo,
            self.cond_input
        ):
            w.setEnabled(enabled)

    def start_stop_button_method(self):
        if self.start_stop_btn.isChecked():
            t1 = self.left_slider.value() / 10.0
            t2 = self.right_slider.value() / 10.0
            m1 = self.left_mass_input.value()
            m2 = self.right_mass_input.value()
            c1 = self.left_hcap_input.value()
            c2 = self.right_hcap_input.value()

            self.body1 = Body(m1, c1, t1)
            self.body2 = Body(m2, c2, t2)

            self.elapsed_time = 0.0
            self.time_label.setText("Elapsed: 0.0 s")
            self.time_history = [0.0]
            self.body1_temp_history = [t1]
            self.body2_temp_history = [t2]

            self.start_stop_btn.setText("Stop")
            self.set_inputs_enabled(False)
            self.timer.start()
        else:
            self.timer.stop()
            self.start_stop_btn.setText("Start")
            self.set_inputs_enabled(True)

    def timer_method(self):
        if self.body1 is None or self.body2 is None:
            return

        sigma = self.cond_input.value()
        t1 = self.body1.temperature
        t2 = self.body2.temperature

        i1 = sigma * (t2 - t1)
        i2 = sigma * (t1 - t2)

        p1 = self.left_power_input.value()
        p2 = self.right_power_input.value()

        q1 = i1 * self.dt + p1 * self.dt
        q2 = i2 * self.dt + p2 * self.dt

        new_t1 = self.body1.add_heat(q1)
        new_t2 = self.body2.add_heat(q2)

        new_t1 = max(0.0, min(200.0, new_t1))
        new_t2 = max(0.0, min(200.0, new_t2))
        self.body1.temperature = new_t1
        self.body2.temperature = new_t2

        self.elapsed_time += self.dt
        self.time_label.setText(f"Elapsed: {self.elapsed_time:.1f} s")
        self.time_history.append(self.elapsed_time)
        self.body1_temp_history.append(new_t1)
        self.body2_temp_history.append(new_t2)

        self.left_slider.blockSignals(True)
        self.right_slider.blockSignals(True)
        self.left_slider.setValue(int(round(new_t1 * 10)))
        self.right_slider.setValue(int(round(new_t2 * 10)))
        self.left_slider.blockSignals(False)
        self.right_slider.blockSignals(False)

        self.left_temp_display.setValue(new_t1)
        self.right_temp_display.setValue(new_t2)
        self.left_block.set_state(new_t1, p1)
        self.right_block.set_state(new_t2, p2)

        heat_flow_left_to_right = sigma * (new_t1 - new_t2)
        self.bridge_widget.update_bridge(new_t1, new_t2, heat_flow_left_to_right, advance_phase=True)

        if self.auto_stop_cb.isChecked() and p1 == 0.0 and p2 == 0.0:
            if abs(new_t1 - new_t2) < 0.1:
                self.start_stop_btn.setChecked(False)
                self.start_stop_button_method()
                QMessageBox.information(
                    self, "Equilibrium Reached", "Temperatures equalized. Simulation stopped automatically."
                )

    def open_graph_window(self):
        self.graph_window.show()
        self.graph_window.raise_()

    def open_about_window(self):
        self.about_window.show()
        self.about_window.raise_()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HeatTransfer()
    window.show()
    sys.exit(app.exec_())