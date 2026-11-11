"""Modal deployment for the translator app.

Test:   uv run modal serve serve.py
Deploy: uv run modal deploy serve.py
"""

import os
import subprocess
from pathlib import Path

import modal

LOCAL_DIR = Path(__file__).parent
REMOTE_DIR = "/root/app"
VOLUME_DIR = "/data"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install_from_requirements(str(LOCAL_DIR / "requirements.txt"))
    .add_local_dir(
        LOCAL_DIR,
        REMOTE_DIR,
           ignore=[
       ".env", "*.db", ".venv", ".git", "__pycache__", ".ipynb_checkpoints",
       ".mypy_cache", ".ruff_cache", ".pytest_cache", ".agents", ".claude",
       ".audio_cache"
   ]
    )
)

volume = modal.Volume.from_name("translator-french-data", create_if_missing=True)
app = modal.App("translator-french", image=image)


@app.function(
    secrets=[modal.Secret.from_name("anthropic-secret"),
             modal.Secret.from_name("translator-password"),
             modal.Secret.from_name("ELEVEN_SECRETS")],
    volumes={VOLUME_DIR: volume},
    max_containers=1,          # one container = no SQLite write conflicts
    scaledown_window=15 * 60,  # stay warm 15 min after last use
)
@modal.concurrent(max_inputs=100)
@modal.web_server(8000, startup_timeout=80, label ="french-translator")
def run() -> None:
    cmd = (
        f"cd {REMOTE_DIR} && streamlit run app.py"
        " --server.port 8000 --server.address 0.0.0.0 --server.headless true"
        " --server.enableCORS=false --server.enableXsrfProtection=false"
    )
    env = {
       **os.environ,
       "DB_PATH": f"{VOLUME_DIR}/translations.db",
       "ANTHROPIC_API_KEY": os.environ["FRENCH_KEY"],
       "APP_PASSWORD": os.environ["FRENCH_PASSWORD"],
       "ELEVEN_KEY": os.environ["FRENCH_SPEAKING_KEY"],
    "AUDIO_DIR": f"{VOLUME_DIR}/audio",
   }
    subprocess.Popen(cmd, shell=True, env=env)