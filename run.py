"""Entry point: python run.py → http://127.0.0.1:5000

Binds loopback only. This is a local single-user tool with no authentication, so it
is never meant to be reachable from the network.
"""

from app import create_app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
