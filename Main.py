import os
import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QGridLayout,
    QSlider, QLabel, QDoubleSpinBox, QPushButton, QComboBox,
    QCheckBox, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer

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

        self.setWindowTitle("Heat Transfer")
        self.resize(840, 520)
        self.setupUI()
        self.load_stylesheet()
        self.left_temperature_changed()
        self.right_temperature_changed()

    def load_stylesheet(self):
        qss_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.qss")
        if os.path.exists(qss_path):
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    @staticmethod
    def temp_to_red_color(temp):
        ratio = max(0.0, min(1.0, temp / 200.0))
        green_blue = int(255 - ratio * 220)
        return f"rgb(255, {green_blue}, {green_blue})"

    def setupUI(self):
        root_layout = QVBoxLayout()
        top_layout = QHBoxLayout()

        left_col = QVBoxLayout()
        left_visual = QHBoxLayout()

        self.left_slider = QSlider(Qt.Vertical)
        self.left_slider.setRange(0, 2000)
        self.left_slider.setValue(2000)
        self.left_slider.valueChanged.connect(self.left_temperature_changed)
        left_visual.addWidget(self.left_slider)

        self.left_box = QLabel()
        self.left_box.setMinimumSize(130, 170)
        left_visual.addWidget(self.left_box)
        left_col.addLayout(left_visual)

        left_form = QGridLayout()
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
        left_form.addWidget(self.left_power_input, 4, 1)

        left_col.addLayout(left_form)
        top_layout.addLayout(left_col)

        center_col = QVBoxLayout()
        center_col.setAlignment(Qt.AlignCenter)
        center_col.setSpacing(10)

        cond_label = QLabel("Conductivity")
        cond_label.setAlignment(Qt.AlignCenter)
        center_col.addWidget(cond_label)

        self.cond_input = QDoubleSpinBox()
        self.cond_input.setRange(0.01, 500.0)
        self.cond_input.setDecimals(2)
        self.cond_input.setSuffix(" J/s°C")
        self.cond_input.setValue(1.00)
        center_col.addWidget(self.cond_input)

        self.flux_label = QLabel("Flux: 0.00 W  (--)")
        self.flux_label.setAlignment(Qt.AlignCenter)
        center_col.addWidget(self.flux_label)

        self.start_stop_btn = QPushButton("Start")
        self.start_stop_btn.setCheckable(True)
        self.start_stop_btn.clicked.connect(self.start_stop_button_method)
        center_col.addWidget(self.start_stop_btn)

        self.graphs_btn = QPushButton("Graphs")
        self.graphs_btn.clicked.connect(self.open_graph_window)
        center_col.addWidget(self.graphs_btn)

        self.about_btn = QPushButton("About")
        self.about_btn.clicked.connect(self.open_about_window)
        center_col.addWidget(self.about_btn)

        self.auto_stop_cb = QCheckBox("Auto-stop at equilibrium")
        self.auto_stop_cb.setChecked(True)
        center_col.addWidget(self.auto_stop_cb)

        top_layout.addLayout(center_col)

        right_col = QVBoxLayout()
        right_visual = QHBoxLayout()

        self.right_box = QLabel()
        self.right_box.setMinimumSize(130, 170)
        right_visual.addWidget(self.right_box)

        self.right_slider = QSlider(Qt.Vertical)
        self.right_slider.setRange(0, 2000)
        self.right_slider.setValue(0)
        self.right_slider.valueChanged.connect(self.right_temperature_changed)
        right_visual.addWidget(self.right_slider)

        right_col.addLayout(right_visual)

        right_form = QGridLayout()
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
        right_form.addWidget(self.right_power_input, 4, 1)

        right_col.addLayout(right_form)
        top_layout.addLayout(right_col)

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

    def left_temperature_changed(self):
        temp = self.left_slider.value() / 10.0
        self.left_temp_display.setValue(temp)
        color = self.temp_to_red_color(temp)
        self.left_box.setStyleSheet(f"background-color: {color}; border: 2px solid #334155; border-radius: 6px;")

    def right_temperature_changed(self):
        temp = self.right_slider.value() / 10.0
        self.right_temp_display.setValue(temp)
        color = self.temp_to_red_color(temp)
        self.right_box.setStyleSheet(f"background-color: {color}; border: 2px solid #334155; border-radius: 6px;")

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
        self.left_box.setStyleSheet(
            f"background-color: {self.temp_to_red_color(new_t1)}; border: 2px solid #334155; border-radius: 6px;"
        )
        self.right_box.setStyleSheet(
            f"background-color: {self.temp_to_red_color(new_t2)}; border: 2px solid #334155; border-radius: 6px;"
        )

        if abs(i1) < 1e-3:
            direction = "--"
        elif i1 > 0:
            direction = "->"
        else:
            direction = "<-"
        self.flux_label.setText(f"Flux: {abs(i1):.2f} W  ({direction})")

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