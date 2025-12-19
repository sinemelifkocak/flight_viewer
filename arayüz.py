import sys
import requests
from PyQt5.QtWidgets import *
from PyQt5.QtGui import QColor, QBrush
from PyQt5.QtCore import QTimer
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg, NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

COLORS = ["red", "blue", "green", "orange", "purple", "brown", "magenta", "cyan"]

# ----------------------- PLOT CANVAS -----------------------
class PlotCanvas(FigureCanvasQTAgg):
    def __init__(self):
        self.fig = Figure()
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.routes = {}
        self.start_points = {}
        self.end_points = {}
        self.ax.set_xlabel("Boylam")
        self.ax.set_ylabel("Enlem")
        self.ax.grid(True)

    def init_team(self, team, points, color):
        start = self.ax.scatter(points[0]["iha_boylam"], points[0]["iha_enlem"], color="green", s=80, zorder=5)
        end = self.ax.scatter(points[-1]["iha_boylam"], points[-1]["iha_enlem"], color="red", s=80, zorder=5)
        line, = self.ax.plot([], [], color=color, label=f"Takım {team}")
        self.routes[team] = {"line": line, "points": points, "index": 0}
        self.start_points[team] = start
        self.end_points[team] = end
        self.ax.legend()
        self.draw()

    def update_animation(self):
        for team, data in self.routes.items():
            if data["index"] < len(data["points"]):
                data["index"] += 1
                subset = data["points"][:data["index"]]
                x = [p["iha_boylam"] for p in subset]
                y = [p["iha_enlem"] for p in subset]
                data["line"].set_data(x, y)
        self.draw()

    def clear_plot(self):
        self.ax.cla()
        self.routes.clear()
        self.start_points.clear()
        self.end_points.clear()
        self.ax.set_xlabel("Boylam")
        self.ax.set_ylabel("Enlem")
        self.ax.grid(True)
        self.draw()

# ----------------------- TELEMETRY PANEL -----------------------
class TelemetryPanel(QTableWidget):
    def __init__(self):
        super().__init__(0, 7)
        self.setHorizontalHeaderLabels([
            "Takım", "Nokta Sayısı", "Enlem", "Boylam", "İrtifa", "Hız", "Yönelme"
        ])
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setStyleSheet("alternate-background-color: #f0f0f0; background-color: #ffffff;")

    def update_data(self, data_all):
        self.setRowCount(len(data_all))
        for row_idx, (team, data) in enumerate(data_all.items()):
            if not data:
                continue
            last_point = data[-1]

            # Nokta sayısı eklendi
            self.setItem(row_idx, 0, QTableWidgetItem(str(team)))
            self.setItem(row_idx, 1, QTableWidgetItem(str(len(data))))
            self.setItem(row_idx, 2, QTableWidgetItem(str(last_point.get("iha_enlem",""))))
            self.setItem(row_idx, 3, QTableWidgetItem(str(last_point.get("iha_boylam",""))))
            self.setItem(row_idx, 4, QTableWidgetItem(str(last_point.get("iha_irtifa",""))))
            self.setItem(row_idx, 5, QTableWidgetItem(str(last_point.get("iha_hizi",""))))
            self.setItem(row_idx, 6, QTableWidgetItem(str(last_point.get("iha_yonelme",""))))

            # Renk kodlaması
            hiz = last_point.get("iha_hizi",0)
            if hiz <= 1: hiz_color = QColor("blue")
            elif hiz <= 10: hiz_color = QColor("green")
            else: hiz_color = QColor("red")
            self.item(row_idx, 5).setForeground(QBrush(hiz_color))

            irtifa = last_point.get("iha_irtifa",0)
            if irtifa < 10: irtifa_color = QColor(173,216,230)
            elif irtifa <= 100: irtifa_color = QColor(144,238,144)
            else: irtifa_color = QColor(255,182,193)
            self.item(row_idx, 4).setBackground(QBrush(irtifa_color))

# ----------------------- MAIN WINDOW -----------------------
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mini GCS – Animasyonlu İHA Takip Sistemi")

        self.canvas = PlotCanvas()
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.telemetry_panel = TelemetryPanel()
        self.team_colors = {}
        self.telemetry_data = {}
        self.selected_teams = []

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.MultiSelection)
        for i in range(1, 20):
            self.list_widget.addItem(f"Takım {i}")

        self.start_button = QPushButton("Animasyonu Başlat")
        self.start_button.clicked.connect(self.start_animation)

        self.clear_button = QPushButton("Grafiği Temizle")
        self.clear_button.clicked.connect(self.clear_graph)

        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("Takımlar"))
        left_layout.addWidget(self.list_widget)
        left_layout.addWidget(self.start_button)
        left_layout.addWidget(self.clear_button)
        left_layout.addStretch()
        left_layout.addWidget(QLabel("Telemetri (Son Konum)"))
        left_layout.addWidget(self.telemetry_panel)

        main_layout = QHBoxLayout()
        right_layout = QVBoxLayout()
        right_layout.addWidget(self.toolbar)
        right_layout.addWidget(self.canvas)
        main_layout.addLayout(left_layout, 1)
        main_layout.addLayout(right_layout, 4)
        self.setLayout(main_layout)

        self.timer = QTimer()
        self.timer.timeout.connect(self.animate)
        self.animation_running = False

    def start_animation(self):
        selected_items = self.list_widget.selectedItems()
        self.selected_teams = [int(item.text().split()[-1]) for item in selected_items]
        if not self.selected_teams:
            QMessageBox.warning(self, "Hata", "Lütfen en az bir takım seçin")
            return

        self.clear_graph()
        for team in self.selected_teams:
            self.load_team(team)

        self.telemetry_panel.update_data(self.telemetry_data)
        self.animation_running = True
        self.timer.start(200)

    def load_team(self, team):
        try:
            response = requests.post("http://127.0.0.1:5000/get_iha", json={"takim_numarasi": team}).json()
            if not response:
                QMessageBox.warning(self, "Hata", f"Takım {team} verisi yok")
                return
        except:
            QMessageBox.warning(self, "Hata", "Server çalışıyor mu?")
            return

        points = []
        for paket in response:
            if "konumBilgileri" in paket:
                points.extend(paket["konumBilgileri"])
            else:
                points.append(paket)

        color = COLORS[team % len(COLORS)]
        self.team_colors[team] = color
        self.canvas.init_team(team, points, color)
        self.telemetry_data[team] = points

    def animate(self):
        if self.animation_running:
            self.canvas.update_animation()

    def clear_graph(self):
        self.timer.stop()
        self.animation_running = False
        self.canvas.clear_plot()
        self.telemetry_data.clear()

# ----------------------- MAIN -----------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.resize(1400, 800)
    window.show()
    sys.exit(app.exec_())

