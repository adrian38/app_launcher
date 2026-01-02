import subprocess
import time

def launch_apps(apps):
    for app in apps:
        print(f"Lanzando {app['alias']} – esperando {app['delay']}s")
        time.sleep(app["delay"])
        subprocess.Popen(app["path"])

