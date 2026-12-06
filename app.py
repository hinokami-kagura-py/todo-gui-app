"""ToDo アプリ（課題41・42 用）。Python 標準ライブラリだけで動く。

起動: python app.py  → ブラウザで http://127.0.0.1:8766 を開く
保存先: 同じフォルダの todo.db（SQLite）。画面を閉じても、ここに残る。

API（画面の JavaScript が呼ぶ窓口。課題52 の「API」の実例）
  GET    /api/todos            一覧を読む        （CRUD の R）
  POST   /api/todos            1件追加 {title}   （C）
  PATCH  /api/todos/<id>       完了を切り替え    （U）
  DELETE /api/todos/<id>       1件削除           （D）
"""
import json, sqlite3, datetime, pathlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
DB = HERE / "todo.db"
PORT = 8766


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,   -- 1件ずつ見分ける番号
        title TEXT NOT NULL,                    -- やること
        done INTEGER NOT NULL DEFAULT 0,        -- 0=未完了 1=完了
        created_at TEXT NOT NULL                -- 登録日時
    )""")
    return con


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _id(self):
        try:
            return int(self.path.rstrip("/").split("/")[-1])
        except ValueError:
            return None

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/todos":
            with db() as con:
                rows = con.execute("SELECT id, title, done, created_at FROM todos ORDER BY id").fetchall()
            return self._send(200, [dict(r) for r in rows])
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/todos":
            return self._send(404, {"error": "not found"})
        n = int(self.headers.get("Content-Length", 0))
        title = (json.loads(self.rfile.read(n) or b"{}").get("title") or "").strip()
        if not title:  # 空のまま追加させない
            return self._send(400, {"error": "title is empty"})
        now = datetime.datetime.now().isoformat(timespec="seconds")
        with db() as con:
            cur = con.execute("INSERT INTO todos (title, done, created_at) VALUES (?, 0, ?)", (title, now))
        self._send(201, {"id": cur.lastrowid})

    def do_PATCH(self):
        i = self._id()
        with db() as con:
            con.execute("UPDATE todos SET done = 1 - done WHERE id = ?", (i,))
        self._send(200, {"id": i})

    def do_DELETE(self):
        i = self._id()
        with db() as con:
            con.execute("DELETE FROM todos WHERE id = ?", (i,))
        self._send(200, {"id": i})

    def log_message(self, *a):  # 端末を静かにする
        pass


if __name__ == "__main__":
    print(f"http://127.0.0.1:{PORT} を開いてください（止めるときは Ctrl+C）")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
