import logging
from playwright.sync_api import sync_playwright, TimeoutError

# ================= CONFIG =================
ROUTER_URL = "http://192.168.1.1"
USERNAME = "user"       # o "user"
PASSWORD = "user" # <-- ponla aquí

# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def reboot_router():
    logging.info("Iniciando proceso de reinicio del router")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # -------------------------------------------------
        # 1️⃣ Acceso inicial
        # -------------------------------------------------
        logging.info("Abriendo panel del router")
        page.goto(ROUTER_URL, timeout=20000)

        # -------------------------------------------------
        # 2️⃣ Login
        # -------------------------------------------------
        logging.info("Esperando formulario de login")
        page.wait_for_selector("#pc-login-password", timeout=15000)

        logging.info("Introduciendo credenciales")
        page.fill("#pc-login-user", USERNAME)
        page.fill("#pc-login-password", PASSWORD)
        page.click("#pc-login-btn")

        # -------------------------------------------------
        # 3️⃣ Forzar sesión si hay otro usuario
        # -------------------------------------------------
        try:
            page.wait_for_selector(
                "span.text:has-text('Solo un dispositivo puede iniciar sesión')",
                timeout=5000
            )
            logging.warning("Sesión activa detectada, forzando login")
            page.click("#confirm-yes")
        except TimeoutError:
            logging.info("No había sesión activa")

        # -------------------------------------------------
        # 4️⃣ Esperar carga del panel
        # -------------------------------------------------
        logging.info("Esperando panel principal")
        page.wait_for_load_state("networkidle", timeout=20000)

        # -------------------------------------------------
        # 5️⃣ Navegar al reboot (click por JS para evitar overlays)
        # -------------------------------------------------
        logging.info("Ejecutando acción de reinicio")

        page.evaluate("""
            () => {
                const btn = document.querySelector('#topReboot')
                         || document.querySelector('a[onclick*="reboot"]');
                if (btn) btn.click();
            }
        """)

        # -------------------------------------------------
        # 6️⃣ Confirmación del reboot
        # -------------------------------------------------
        logging.info("Esperando confirmación de reinicio")

        page.wait_for_selector(
            "span.text:has-text('El dispositivo se reiniciará')",
            timeout=10000
        )

        logging.warning("Confirmación detectada, aceptando")
        page.click("button.btn-msg-ok")

        logging.info("✅ Reinicio confirmado")

        # -------------------------------------------------
        # 7️⃣ El router cae (esto es NORMAL)
        # -------------------------------------------------
        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except TimeoutError:
            logging.info("Conexión perdida: el router se está reiniciando")

        logging.info("Proceso finalizado correctamente")
        browser.close()


if __name__ == "__main__":
    reboot_router()
