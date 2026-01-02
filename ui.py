import threading

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QInputDialog,
    QCheckBox,
    QMessageBox,
)

from launcher import launch_apps
from storage import load_config, save_config


class LauncherUI(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("App Launcher")
        self.resize(750, 450)

        # ---- Load config ----
        self.config = load_config()
        self.apps = self.config["apps"]

        # ---- Layout ----
        layout = QVBoxLayout()

        # ---- Auto-launch checkbox ----
        self.auto_checkbox = QCheckBox("Lanzar automáticamente al iniciar")
        self.auto_checkbox.setChecked(self.config["auto_launch"])
        self.auto_checkbox.stateChanged.connect(self.toggle_auto_launch)
        layout.addWidget(self.auto_checkbox)

        # ---- Table ----
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            ["Alias", "Ruta del programa", "Delay (s)"]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        # ---- Buttons ----
        add_btn = QPushButton("➕ Añadir aplicación")
        add_btn.clicked.connect(self.add_app)
        layout.addWidget(add_btn)

        run_btn = QPushButton("▶ Probar secuencia")
        run_btn.clicked.connect(self.run_manual)
        layout.addWidget(run_btn)

        self.setLayout(layout)

        # ---- Initial table load ----
        self.refresh_table()

        # ---- Auto launch if enabled ----
        if self.config["auto_launch"] and self.apps:
            threading.Thread(
                target=lambda: launch_apps(self.apps),
                daemon=True
            ).start()

    # --------------------------------------------------
    # UI helpers
    # --------------------------------------------------

    def refresh_table(self):
        self.table.setRowCount(len(self.apps))
        for row, app in enumerate(self.apps):
            self.table.setItem(row, 0, QTableWidgetItem(app["alias"]))
            self.table.setItem(row, 1, QTableWidgetItem(app["path"]))
            self.table.setItem(row, 2, QTableWidgetItem(str(app["delay"])))

    # --------------------------------------------------
    # Actions
    # --------------------------------------------------

    def toggle_auto_launch(self, state):
        self.config["auto_launch"] = bool(state)
        save_config(self.config)

    def add_app(self):
        alias, ok = QInputDialog.getText(
            self, "Alias", "Nombre identificador:"
        )
        if not ok or not alias.strip():
            return

        path, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar ejecutable"
        )
        if not path:
            return

        delay, ok = QInputDialog.getInt(
            self,
            "Delay",
            "Segundos de espera tras abrir:",
            5,
            0,
            3600,
        )

        if not ok:
            return

        self.apps.append(
            {
                "alias": alias.strip(),
                "path": path,
                "delay": delay,
            }
        )

        save_config(self.config)
        self.refresh_table()

    def run_manual(self):
        if not self.apps:
            QMessageBox.information(
                self,
                "Sin aplicaciones",
                "No hay aplicaciones configuradas para ejecutar.",
            )
            return

        threading.Thread(
            target=lambda: launch_apps(self.apps),
            daemon=True
        ).start()
