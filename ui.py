import sys
import os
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
    QSystemTrayIcon,
    QMenu,
    QApplication,
)
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt

from launcher import launch_apps
from storage import load_config, save_config


# --------------------------------------------------
# Helper para recursos (CRÍTICO para .exe)
# --------------------------------------------------
def resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class LauncherUI(QWidget):
    def __init__(self):
        super().__init__()

        # --------------------------------------------------
        # Tray-first window behavior
        # --------------------------------------------------
        self.setWindowFlags(Qt.Tool)
        self.hide()

        self.setWindowTitle("App Launcher")
        self.resize(750, 450)

        # --------------------------------------------------
        # Icono (único para todo)
        # --------------------------------------------------
        icon_path = resource_path("icon.ico")
        self.app_icon = QIcon(icon_path)

        if self.app_icon.isNull():
            QMessageBox.critical(
                None,
                "Error",
                f"No se pudo cargar el icono:\n{icon_path}",
            )

        self.setWindowIcon(self.app_icon)

        # --------------------------------------------------
        # State
        # --------------------------------------------------
        self.is_running = False

        # --------------------------------------------------
        # Load config
        # --------------------------------------------------
        self.config = load_config()
        self.apps = self.config.get("apps", [])

        # --------------------------------------------------
        # Layout
        # --------------------------------------------------
        layout = QVBoxLayout()

        self.auto_checkbox = QCheckBox("Lanzar automáticamente al iniciar")
        self.auto_checkbox.setChecked(self.config.get("auto_launch", False))
        self.auto_checkbox.stateChanged.connect(self.toggle_auto_launch)
        layout.addWidget(self.auto_checkbox)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            ["Alias", "Ruta del programa", "Delay (s)"]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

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

        # --------------------------------------------------
        # System Tray (OBLIGATORIO)
        # --------------------------------------------------
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(self.app_icon)
        self.tray.setToolTip("App Launcher")

        tray_menu = QMenu()
        tray_menu.addAction("Abrir").triggered.connect(self.show_normal)
        tray_menu.addAction("Salir").triggered.connect(self.exit_app)

        self.tray.setContextMenu(tray_menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

        # --------------------------------------------------
        # Initial table load
        # --------------------------------------------------
        self.refresh_table()

        # --------------------------------------------------
        # Auto launch
        # --------------------------------------------------
        if self.config.get("auto_launch") and self.apps:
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
        alias, ok = QInputDialog.getText(self, "Alias", "Nombre identificador:")
        if not ok or not alias.strip():
            return

        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar ejecutable")
        if not path:
            return

        delay, ok = QInputDialog.getInt(
            self, "Delay", "Segundos de espera tras abrir:", 5, 0, 3600
        )
        if not ok:
            return

        self.apps.append(
            {"alias": alias.strip(), "path": path, "delay": delay}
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
            self, "Editar delay", "Segundos de espera:", app["delay"], 0, 3600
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

    # --------------------------------------------------
    # System Tray behavior
    # --------------------------------------------------

    def show_normal(self):
        self.setWindowFlags(Qt.Window)
        self.show()
        self.raise_()
        self.activateWindow()

    def exit_app(self):
        self.tray.hide()
        QApplication.quit()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.show_normal()

    def closeEvent(self, event):
        event.ignore()
        self.setWindowFlags(Qt.Tool)
        self.hide()
