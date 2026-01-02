import subprocess
import time
import logging

import win32gui
import win32con


# --------------------------------------------------
# Logging
# --------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("app_launcher")


# --------------------------------------------------
# Window classes we want to control
# --------------------------------------------------
TARGET_CLASSES = {
    # MetaTrader
    "MetaQuotes::MetaTrader::4.00",
    "MetaQuotes::MetaTrader::5.00",

    # Copiix Console
    "WindowsForms10.Window.8.app.0.38a2a76_r3_ad1",
}


# --------------------------------------------------
# Window utilities
# --------------------------------------------------

def list_target_windows():
    """
    Returns a set of HWNDs for all visible windows
    matching our target classes.
    """
    hwnds = set()

    def enum_handler(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return

        cls = win32gui.GetClassName(hwnd)
        if cls in TARGET_CLASSES:
            hwnds.add(hwnd)

    win32gui.EnumWindows(enum_handler, None)
    return hwnds


def minimize_hwnds(hwnds):
    for hwnd in hwnds:
        title = win32gui.GetWindowText(hwnd)
        cls = win32gui.GetClassName(hwnd)
        logger.info(f"Minimizando nueva instancia [{cls}]: '{title}'")
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)


def wait_for_new_window(previous_hwnds, timeout=90, interval=0.3):
    """
    Waits until a NEW window (not in previous_hwnds)
    appears among the target classes.
    """
    logger.info("Esperando nueva ventana objetivo…")
    end_time = time.time() + timeout

    while time.time() < end_time:
        current = list_target_windows()
        new_hwnds = current - previous_hwnds

        if new_hwnds:
            return new_hwnds

        time.sleep(interval)

    logger.warning("Timeout: no apareció nueva ventana objetivo")
    return set()


# --------------------------------------------------
# Main launcher
# --------------------------------------------------

def launch_apps(apps):
    for app in apps:
        logger.info(f"==== Lanzando: {app['alias']} ====")

        delay = app.get("delay", 0)
        logger.info(f"Esperando {delay}s antes de la siguiente app")
        time.sleep(delay)

        # Snapshot BEFORE launching
        before = list_target_windows()
        logger.info(f"Ventanas objetivo antes: {len(before)}")

        try:
            subprocess.Popen(app["path"])
        except Exception as e:
            logger.error(f"Error al lanzar {app['alias']}: {e}")
            continue

        # Wait only for the NEW window
        new_hwnds = wait_for_new_window(before)

        if new_hwnds:
            minimize_hwnds(new_hwnds)
        else:
            logger.warning(
                f"No se detectó nueva ventana para '{app['alias']}'"
            )


