import json

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "auto_launch": False,
    "apps": []
}

def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if "apps" not in data:
                data["apps"] = []
            if "auto_launch" not in data:
                data["auto_launch"] = False
            return data
    except (FileNotFoundError, json.JSONDecodeError):
        return DEFAULT_CONFIG.copy()

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
