import csv
import os
from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QComboBox, QPushButton, QMessageBox, QFrame, QLabel
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class GraphWindow(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("Thermal Analysis — Graph Window")
        self.resize(840, 520)
        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(14)

        chart_card = QFrame()
        chart_card.setObjectName("Card")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(10, 10, 10, 10)

        self.figure = Figure(figsize=(6, 4), facecolor="#1e293b")
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        self.style_axes()
        chart_layout.addWidget(self.canvas)
        main_layout.addWidget(chart_card, stretch=3)

        controls_card = QFrame()
        controls_card.setObjectName("Card")
        controls_layout = QVBoxLayout(controls_card)
        controls_layout.setContentsMargins(16, 16, 16, 16)
        controls_layout.setSpacing(12)

        sec_lbl = QLabel("DATA SERIES")
        sec_lbl.setObjectName("SectionTitle")
        controls_layout.addWidget(sec_lbl)

        self.body_combo = QComboBox()
        self.body_combo.addItems(["Body 1", "Body 2", "Both Bodies"])
        controls_layout.addWidget(self.body_combo)

        self.draw_btn = QPushButton("Draw")
        self.draw_btn.setObjectName("StartBtn")
        self.draw_btn.clicked.connect(self.draw_graph)
        controls_layout.addWidget(self.draw_btn)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear_graph)
        controls_layout.addWidget(self.clear_btn)

        self.export_btn = QPushButton("Export to CSV")
        self.export_btn.clicked.connect(self.export_to_csv)
        controls_layout.addWidget(self.export_btn)

        controls_layout.addStretch()
        main_layout.addWidget(controls_card, stretch=1)

        self.setLayout(main_layout)

    def style_axes(self):
        self.ax.set_facecolor("#0f172a")
        self.ax.set_xlabel("Time (s)", color="#cbd5e1", fontsize=10, fontweight="bold")
        self.ax.set_ylabel("Temperature (°C)", color="#cbd5e1", fontsize=10, fontweight="bold")
        self.ax.set_title("Temperature Evolution Over Time", color="#f8fafc", fontsize=12, fontweight="bold", pad=10)
        self.ax.tick_params(colors="#94a3b8", labelsize=9)
        for spine in self.ax.spines.values():
            spine.set_color("#334155")
        self.ax.grid(True, linestyle="--", alpha=0.35, color="#475569")

    def draw_graph(self):
        times = self.main_window.time_history
        t1 = self.main_window.body1_temp_history
        t2 = self.main_window.body2_temp_history

        if not times:
            QMessageBox.information(self, "No Data", "Run the simulation first to collect data.")
            return

        selection = self.body_combo.currentText()
        if selection in ("Body 1", "Both Bodies"):
            self.ax.plot(times, t1, color="#f87171", linewidth=2.4, label="Body 1")
            self.ax.fill_between(times, t1, color="#ef4444", alpha=0.08)
        if selection in ("Body 2", "Both Bodies"):
            self.ax.plot(times, t2, color="#38bdf8", linewidth=2.4, label="Body 2")
            self.ax.fill_between(times, t2, color="#0ea5e9", alpha=0.08)

        self.style_axes()
        handles, labels = self.ax.get_legend_handles_labels()
        if handles:
            unique = dict(zip(labels, handles))
            leg = self.ax.legend(unique.values(), unique.keys(), facecolor="#1e293b", edgecolor="#334155")
            for text in leg.get_texts():
                text.set_color("#f8fafc")

        self.figure.tight_layout()
        self.canvas.draw()

    def clear_graph(self):
        self.ax.clear()
        self.style_axes()
        self.canvas.draw()

    def export_to_csv(self):
        times = self.main_window.time_history
        t1 = self.main_window.body1_temp_history
        t2 = self.main_window.body2_temp_history

        if not times:
            QMessageBox.information(self, "No Data", "No simulation data to export.")
            return

        csv_path = os.path.abspath("simulation_data.csv")
        with open(csv_path, mode="w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Time (s)", "Temperature 1 (°C)", "Temperature 2 (°C)"])
            for t, temp1, temp2 in zip(times, t1, t2):
                writer.writerow([f"{t:.3f}", f"{temp1:.4f}", f"{temp2:.4f}"])

        try:
            os.startfile(csv_path)
        except Exception as e:
            QMessageBox.information(self, "Exported", f"Saved to:\n{csv_path}\n({e})")