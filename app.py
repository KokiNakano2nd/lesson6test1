import html
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def bmi_label(bmi):
    if bmi <= 0:
        return "-"
    if bmi < 18.5:
        return "低体重"
    if bmi < 25:
        return "標準"
    if bmi < 30:
        return "肥満(1度)"
    if bmi < 35:
        return "肥満(2度)"
    if bmi < 40:
        return "肥満(3度)"
    return "肥満(4度)"


def render_page(height="", weight="", bmi_text="-", result_text="身長と体重を入力して計算してください。"):
    safe_height = html.escape(height)
    safe_weight = html.escape(weight)
    safe_bmi = html.escape(bmi_text)
    safe_result = html.escape(result_text)
    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BMI計算機</title>
  <style>
    :root {{
      color-scheme: light;
      --bg1: #f4efe6;
      --bg2: #d8e8e2;
      --card: #fffdf9;
      --text: #1f2a2e;
      --muted: #5f6b70;
      --accent: #1e7a62;
      --accent-dark: #145543;
      --line: #d7ddd8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Yu Gothic", "Hiragino Kaku Gothic ProN", sans-serif;
      color: var(--text);
      background: linear-gradient(135deg, var(--bg1), var(--bg2));
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 24px;
    }}
    .card {{
      width: min(100%, 560px);
      background: var(--card);
      border: 1px solid rgba(255, 255, 255, 0.7);
      border-radius: 20px;
      padding: 28px;
      box-shadow: 0 18px 50px rgba(31, 42, 46, 0.12);
      backdrop-filter: blur(6px);
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 2rem;
    }}
    p {{
      margin: 0 0 20px;
      color: var(--muted);
      line-height: 1.6;
    }}
    .field {{
      margin-bottom: 16px;
    }}
    label {{
      display: block;
      font-weight: 700;
      margin-bottom: 8px;
    }}
    input {{
      width: 100%;
      padding: 12px 14px;
      border: 1px solid var(--line);
      border-radius: 12px;
      font-size: 1rem;
      background: #ffffff;
    }}
    .actions {{
      display: flex;
      gap: 12px;
      margin-top: 20px;
      flex-wrap: wrap;
    }}
    button {{
      border: 0;
      border-radius: 12px;
      padding: 12px 18px;
      font-size: 1rem;
      cursor: pointer;
      transition: transform 0.15s ease, opacity 0.15s ease;
    }}
    button:hover {{
      transform: translateY(-1px);
      opacity: 0.95;
    }}
    .primary {{
      background: var(--accent);
      color: #ffffff;
    }}
    .secondary {{
      background: #eef3f1;
      color: var(--text);
    }}
    .result {{
      margin-top: 24px;
      padding: 18px;
      border-radius: 16px;
      background: #f6faf8;
      border: 1px solid #dbe8e2;
    }}
    .result strong {{
      display: block;
      font-size: 1.4rem;
      margin-bottom: 6px;
      color: var(--accent-dark);
    }}
    @media (max-width: 480px) {{
      .card {{ padding: 22px; }}
      .actions > * {{ width: 100%; }}
    }}
  </style>
</head>
<body>
  <main class="card">
    <h1>BMI計算機</h1>
    <p>身長(cm)と体重(kg)を入力すると、BMIと判定を表示します。</p>
    <form method="post" accept-charset="utf-8">
      <div class="field">
        <label for="height">身長(cm)</label>
        <input id="height" name="height" type="number" inputmode="decimal" min="0" step="0.1" value="{safe_height}" placeholder="例: 170">
      </div>
      <div class="field">
        <label for="weight">体重(kg)</label>
        <input id="weight" name="weight" type="number" inputmode="decimal" min="0" step="0.1" value="{safe_weight}" placeholder="例: 65">
      </div>
      <div class="actions">
        <button class="primary" type="submit">計算する</button>
        <button class="secondary" type="reset">クリア</button>
      </div>
    </form>
    <section class="result" aria-live="polite">
      <strong>BMI: {safe_bmi}</strong>
      <span>{safe_result}</span>
    </section>
  </main>
</body>
</html>
"""


class AppHandler(BaseHTTPRequestHandler):
    def send_html(self, content):
        encoded = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        self.send_html(render_page())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        form = parse_qs(body)
        height = form.get("height", [""])[0]
        weight = form.get("weight", [""])[0]

        height_cm = to_float(height)
        weight_kg = to_float(weight)
        height_m = height_cm / 100 if height_cm > 0 else 0

        if height_m > 0 and weight_kg > 0:
            bmi = weight_kg / (height_m * height_m)
            bmi_text = f"{bmi:.2f}"
            result_text = f"判定: {bmi_label(bmi)}"
        else:
            bmi_text = "-"
            result_text = "数値を正しく入力してください。例外時は0として扱います。"

        self.send_html(render_page(height, weight, bmi_text, result_text))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), AppHandler)
    print(f"Serving on http://0.0.0.0:{port}")
    server.serve_forever()
