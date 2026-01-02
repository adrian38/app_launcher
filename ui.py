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

        # ---- State ----
        self.is_running = False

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

        edit_btn = QPushButton("✏ Editar aplicación")
        edit_btn.clicked.connect(self.edit_app)
        layout.addWidget(edit_btn)

        delete_btn = QPushButton("❌ Eliminar aplicación")
        delete_btn.clicked.connect(self.delete_app)
        layout.addWidget(delete_btn)

        run_btn = QPushButton("▶ Probar secuencia")
        run_btn.clicked.connect(self.run_manual)
        layout.addWidget(run_btn)

        self.setLayout(layout)

        # ---- Initial table load ----
        self.refresh_table()

        # ---- Auto launch if enabled ----
        if self.config["auto_launch"] and self.apps:
            self.start_sequence()

    # --------------------------------------------------
    # Helpers
    # --------------------------------------------------

    def refresh_table(self):
        self.table.setRowCount(len(self.apps))
        for row, app in enumerate(self.apps):
            self.table.setItem(row, 0, QTableWidgetItem(app["alias"]))
            self.table.setItem(row, 1, QTableWidgetItem(app["path"]))
            self.table.setItem(row, 2, QTableWidgetItem(str(app["delay"])))

    def get_selected_row(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(
                self,
                "Selección requerida",
                "Selecciona una aplicación en la tabla.",
            )
            return None
        return row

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

    def edit_app(self):
        row = self.get_selected_row()
        if row is None:
            return

        app = self.apps[row]

        alias, ok = QInputDialog.getText(
            self, "Editar alias", "Nombre:", text=app["alias"]
        )
        if not ok or not alias.strip():
            return

        path, _ = QFileDialog.getOpenFileName(
            self, "Editar ejecutable", app["path"]
        )
        if not path:
            return

        delay, ok = QInputDialog.getInt(
            self,
            "Editar delay",
            "Segundos de espera:",
            app["delay"],
            0,
            3600,
        )
        if not ok:
            return

        self.apps[row] = {
            "alias": alias.strip(),
            "path": path,
            "delay": delay,
        }

        save_config(self.config)
        self.refresh_table()

    def delete_app(self):
        row = self.get_selected_row()
        if row is None:
            return

        reply = QMessageBox.question(
            self,
            "Confirmar eliminación",
            f"¿Eliminar '{self.apps[row]['alias']}'?",
            QMessageBox.Yes | QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            del self.apps[row]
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

        self.start_sequence()

    # --------------------------------------------------
    # Execution control
    # --------------------------------------------------

    def start_sequence(self):
        if self.is_running:
            return

        self.is_running = True
        threading.Thread(
            target=self._run_sequence,
            daemon=True,
        ).start()

    def _run_sequence(self):
        try:
            launch_apps(self.apps)
        finally:
            self.is_running = False
