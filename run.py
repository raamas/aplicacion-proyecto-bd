import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # debug se controla por entorno; por defecto apagado para no exponer debugger.
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug)
