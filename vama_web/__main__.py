"""Run the site on this computer without opening a browser:

python -m vama_web
"""

import os

from . import create_app
from .payment_watch import start_payment_watch
from .settings import DEVELOPMENT, load_env_file, read_setting

if __name__ == "__main__":
    load_env_file()
    if not read_setting("VAMA_ENV"):
        # This site can only be opened on this computer.
        os.environ["VAMA_ENV"] = DEVELOPMENT
    app = create_app()
    start_payment_watch(app)
    app.run(host="127.0.0.1", port=5000)
