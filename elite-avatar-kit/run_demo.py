"""Run the Elite AI avatar prototype on its own (no quote-saas needed).

    python run_demo.py            # http://127.0.0.1:5055/elite-avatar/demo
    python run_demo.py --port 8000

Mock mode by default: no API key, no network calls, fake data only.
"""

import argparse
import logging

from elite_avatar import create_demo_app


def main():
    parser = argparse.ArgumentParser(description="Elite AI avatar demo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5055)
    parser.add_argument("--db", default=None, help="SQLite file (default: memory only)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    app = create_demo_app(db_path=args.db)
    print(f"\n  Elite AI avatar demo:  http://{args.host}:{args.port}/elite-avatar/demo\n")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
