import os
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path

# =========================
# CONFIGURACIÓN
# =========================
MINUTES_BACK = 60            # ventana de búsqueda hacia atrás
SEARCH_EVERY_MINUTES = 5     # frecuencia de ejecución
ERROR_PHRASE = "connect failed [No hay conexión]"

# =========================
# LOGGING
# =========================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

APPDATA = os.environ.get("APPDATA")
TERMINAL_ROOT = Path(APPDATA) / "MetaQuotes" / "Terminal"


def today_log_name() -> str:
    return datetime.now().strftime("%Y%m%d.log")


def decode_log_bytes(data: bytes) -> str:
    # UTF-16 con BOM
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")

    # Heurística UTF-16 sin BOM
    if data.count(b"\x00") / max(len(data), 1) > 0.1:
        try:
            return data.decode("utf-16-le", errors="replace")
        except Exception:
            return data.decode("utf-16-be", errors="replace")

    # UTF-8
    try:
        return data.decode("utf-8", errors="strict")
    except Exception:
        return data.decode("cp1252", errors="replace")


def read_log_text(log_path: Path) -> str:
    return decode_log_bytes(log_path.read_bytes())


def parse_log_time(line: str) -> datetime | None:
    try:
        parts = line.split("\t")
        if len(parts) < 2:
            return None

        time_str = parts[1].strip()
        return datetime.strptime(
            f"{datetime.now().date()} {time_str}",
            "%Y-%m-%d %H:%M:%S.%f",
        )
    except Exception:
        return None


def check_log(log_path: Path, minutes_back: int) -> bool:
    cutoff = datetime.now() - timedelta(minutes=minutes_back)
    text = read_log_text(log_path)

    for line in reversed(text.splitlines()):
        log_time = parse_log_time(line)
        if not log_time:
            continue

        if log_time < cutoff:
            break

        if ERROR_PHRASE in line:
            logging.warning(
                f"❌ ERROR detectado en {log_path.parent.parent.name} → {line.strip()}"
            )
            return True

    return False


def scan_once():
    today_log = today_log_name()

    for terminal_dir in TERMINAL_ROOT.iterdir():
        if not terminal_dir.is_dir():
            continue

        log_file = terminal_dir / "logs" / today_log

        # regla estricta: SOLO log de hoy
        if not log_file.exists():
            continue

        logging.info(
            f"[{terminal_dir.name}] Analizando log de hoy: {today_log}"
        )

        try:
            has_error = check_log(log_file, MINUTES_BACK)
        except Exception as e:
            logging.error(
                f"[{terminal_dir.name}] Error leyendo {today_log}: {e}"
            )
            continue

        if not has_error:
            logging.info(
                f"[{terminal_dir.name}] OK — sin errores en últimos {MINUTES_BACK} min"
            )


def main():
    if not TERMINAL_ROOT.exists():
        logging.error("No existe carpeta MetaQuotes/Terminal (APPDATA).")
        return

    logging.info("▶ Monitor MT4/MT5 iniciado")

    while True:
        start = datetime.now()
        scan_once()

        logging.info(
            f"⏱ Esperando {SEARCH_EVERY_MINUTES} minutos para próxima revisión..."
        )

        time.sleep(SEARCH_EVERY_MINUTES * 60)

        logging.info(
            f"🔄 Nueva iteración (última: {start.strftime('%H:%M:%S')})"
        )


if __name__ == "__main__":
    main()
