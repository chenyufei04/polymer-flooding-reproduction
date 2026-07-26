import argparse
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"
DEFAULT_PAGE = "results_dashboard.html"


class ResultsRequestHandler(SimpleHTTPRequestHandler):
    """Serve simulation outputs and make the dashboard the default page."""

    def do_GET(self) -> None:
        if self.path in ("", "/"):
            self.path = f"/{DEFAULT_PAGE}"
        super().do_GET()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="在本地 Web 服务中展示聚合物驱模拟结果。"
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="监听地址，默认仅允许本机访问：127.0.0.1",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="监听端口，默认：8000",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="启动服务后不自动打开浏览器",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    dashboard = OUTPUT_DIR / DEFAULT_PAGE
    if not dashboard.exists():
        raise FileNotFoundError(
            f"未找到 {dashboard}，请先运行 python run_single_case.py 生成结果。"
        )

    handler = partial(ResultsRequestHandler, directory=str(OUTPUT_DIR))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    display_host = "127.0.0.1" if args.host == "0.0.0.0" else args.host
    url = f"http://{display_host}:{args.port}/"

    print(f"本地结果页面已启动：{url}")
    print("按 Ctrl+C 停止服务。")

    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n本地结果页面已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
