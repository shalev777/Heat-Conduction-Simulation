from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont


class AboutWindow(QWidget):
    def __init__(self, repo_url="https://github.com/shalev777/Heat-Conduction-Simulation"):
        super().__init__()
        self.repo_url = repo_url
        self.setWindowTitle("About - Heat Conduction")
        self.resize(440, 380)
        self.setup_ui()

    def build_banner_pixmap(self):
        pixmap = QPixmap(380, 120)
        pixmap.fill(QColor("#1e293b"))

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setBrush(QColor("#ef4444"))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(20, 25, 110, 70, 8, 8)

        painter.setBrush(QColor("#3b82f6"))
        painter.drawRoundedRect(250, 25, 110, 70, 8, 8)

        painter.setBrush(QColor("#94a3b8"))
        painter.drawRect(130, 54, 120, 12)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Arial", 13, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "Heat Conduction Sim")
        painter.end()
        return pixmap

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(12)

        banner_label = QLabel()
        banner_label.setPixmap(self.build_banner_pixmap())
        banner_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(banner_label)

        title_label = QLabel("Heat Conduction Simulation")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title_label)

        info_label = QLabel(
            "Course: Computational Physics (Dr. Tal Alon)\n"
            "Includes thermal conduction, active heaters/coolers,\n"
            "material presets, auto-stop, and CSV export."
        )
        info_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(info_label)

        link_label = QLabel(f'<a href="{self.repo_url}">GitHub Repository</a>')
        link_label.setOpenExternalLinks(True)
        link_label.setAlignment(Qt.AlignCenter)
        link_label.setStyleSheet("font-size: 14px;")
        layout.addWidget(link_label)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)

        self.setLayout(layout)