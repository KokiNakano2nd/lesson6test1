import html
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs


BMI_BANDS = [
    {"max": 18.5, "label": "低体重", "tone": "low"},
    {"max": 25.0, "label": "普通体重", "tone": "good"},
    {"max": 30.0, "label": "肥満 1度", "tone": "caution"},
    {"max": 35.0, "label": "肥満 2度", "tone": "warn"},
    {"max": 40.0, "label": "肥満 3度", "tone": "warn"},
    {"max": float("inf"), "label": "肥満 4度", "tone": "danger"},
]


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def classify_bmi(bmi):
    if bmi <= 0:
        return {"label": "-", "tone": "neutral"}

    for band in BMI_BANDS:
        if bmi < band["max"]:
            return {"label": band["label"], "tone": band["tone"]}

    return {"label": "-", "tone": "neutral"}


def bmi_meter_percent(bmi):
    if bmi <= 0:
        return 0
    return max(0, min(100, round((bmi / 40) * 100)))


def healthy_weight_range(height_m):
    if height_m <= 0:
        return "-", "-"

    low = 18.5 * (height_m * height_m)
    high = 25.0 * (height_m * height_m)
    return f"{low:.1f}", f"{high:.1f}"


def advice_message(bmi):
    if bmi <= 0:
        return "身長と体重を入力すると、BMIと目安の体重レンジを表示します。"
    if bmi < 18.5:
        return "低体重です。食事量やたんぱく質量を見直しつつ、無理のない範囲で体調管理を。"
    if bmi < 25:
        return "標準的な範囲です。現在の生活習慣を維持しつつ、睡眠と運動も継続できると安定します。"
    if bmi < 30:
        return "少し高めです。間食や飲み物の見直し、軽い有酸素運動の習慣化が効果的です。"
    return "高めの数値です。急な自己流の制限より、継続できる食事管理と運動計画を優先してください。"


def render_page(
    height="",
    weight="",
    bmi_text="-",
    result_text="身長と体重を入力して計算してください。",
    tone="neutral",
    meter_value=0,
    healthy_low="-",
    healthy_high="-",
    advice="身長と体重を入力すると、BMIと目安の体重レンジを表示します。",
):
    safe_height = html.escape(height)
    safe_weight = html.escape(weight)
    safe_bmi = html.escape(bmi_text)
    safe_result = html.escape(result_text)
    safe_tone = html.escape(tone)
    safe_low = html.escape(healthy_low)
    safe_high = html.escape(healthy_high)
    safe_advice = html.escape(advice)

    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BMIチェッカー</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f7f2ea;
      --panel: rgba(255, 250, 245, 0.88);
      --panel-strong: #fffdf9;
      --text: #1e252b;
      --muted: #66737d;
      --line: rgba(54, 73, 81, 0.12);
      --brand: #0f766e;
      --brand-soft: #d7f1ec;
      --shadow: 0 24px 60px rgba(26, 39, 47, 0.12);
      --neutral: #7a8791;
      --low: #2d6cdf;
      --good: #159a63;
      --caution: #d88912;
      --warn: #ce5b2f;
      --danger: #b42318;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      font-family: "Yu Gothic UI", "Hiragino Sans", sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at top left, rgba(15, 118, 110, 0.14), transparent 28%),
        radial-gradient(circle at bottom right, rgba(216, 137, 18, 0.12), transparent 32%),
        linear-gradient(135deg, #f6eee3 0%, #eef7f5 100%);
      padding: 24px;
      display: grid;
      place-items: center;
    }}
    .shell {{
      width: min(100%, 960px);
      display: grid;
      grid-template-columns: 1.05fr 0.95fr;
      gap: 22px;
      align-items: stretch;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid rgba(255, 255, 255, 0.7);
      border-radius: 28px;
      box-shadow: var(--shadow);
      backdrop-filter: blur(10px);
    }}
    .hero {{
      padding: 30px;
      display: grid;
      gap: 22px;
    }}
    .eyebrow {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      width: fit-content;
      border-radius: 999px;
      background: var(--brand-soft);
      color: var(--brand);
      padding: 8px 12px;
      font-size: 0.9rem;
      font-weight: 700;
      letter-spacing: 0.02em;
    }}
    h1 {{
      margin: 0;
      font-size: clamp(2rem, 4vw, 3.2rem);
      line-height: 1.05;
      letter-spacing: -0.03em;
    }}
    .lead {{
      margin: 0;
      color: var(--muted);
      line-height: 1.7;
      font-size: 1rem;
    }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
    }}
    .stat {{
      background: rgba(255, 255, 255, 0.72);
      border: 1px solid var(--line);
      border-radius: 20px;
      padding: 16px;
    }}
    .stat span {{
      display: block;
      color: var(--muted);
      font-size: 0.85rem;
      margin-bottom: 8px;
    }}
    .stat strong {{
      font-size: 1.05rem;
    }}
    .form-card {{
      padding: 30px;
      background: var(--panel-strong);
    }}
    form {{
      display: grid;
      gap: 16px;
    }}
    .field {{
      display: grid;
      gap: 8px;
    }}
    label {{
      font-weight: 700;
      font-size: 0.95rem;
    }}
    input {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 14px 16px;
      font-size: 1rem;
      background: #fff;
      color: var(--text);
      outline: none;
      transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
    }}
    input:focus {{
      border-color: rgba(15, 118, 110, 0.4);
      box-shadow: 0 0 0 4px rgba(15, 118, 110, 0.11);
      transform: translateY(-1px);
    }}
    .actions {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-top: 6px;
    }}
    button {{
      border: 0;
      border-radius: 16px;
      padding: 13px 18px;
      font-size: 0.98rem;
      font-weight: 700;
      cursor: pointer;
      transition: transform 0.18s ease, box-shadow 0.18s ease, opacity 0.18s ease;
    }}
    button:hover {{
      transform: translateY(-1px);
      box-shadow: 0 10px 24px rgba(30, 37, 43, 0.1);
    }}
    .primary {{
      background: linear-gradient(135deg, #0f766e 0%, #14967f 100%);
      color: #fff;
    }}
    .ghost {{
      background: #f1f5f4;
      color: var(--text);
    }}
    .result {{
      margin-top: 24px;
      padding: 22px;
      border-radius: 22px;
      background: linear-gradient(180deg, #f8fbfa 0%, #f3f7f6 100%);
      border: 1px solid #dce8e4;
      display: grid;
      gap: 16px;
    }}
    .headline {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: start;
    }}
    .headline strong {{
      display: block;
      font-size: 2.3rem;
      line-height: 1;
      letter-spacing: -0.04em;
    }}
    .headline p {{
      margin: 6px 0 0;
      color: var(--muted);
    }}
    .badge {{
      align-self: center;
      border-radius: 999px;
      padding: 8px 12px;
      font-size: 0.9rem;
      font-weight: 700;
      color: var(--{safe_tone});
      background: color-mix(in srgb, var(--{safe_tone}) 12%, white);
      border: 1px solid color-mix(in srgb, var(--{safe_tone}) 22%, white);
      white-space: nowrap;
    }}
    .meter {{
      height: 12px;
      border-radius: 999px;
      background: linear-gradient(90deg, #70a1ff 0%, #4cbf88 45%, #f1b24a 70%, #df6d47 100%);
      position: relative;
      overflow: hidden;
    }}
    .meter::after {{
      content: "";
      position: absolute;
      top: 50%;
      left: clamp(0%, {meter_value}%, 100%);
      width: 18px;
      height: 18px;
      transform: translate(-50%, -50%);
      background: #fff;
      border: 3px solid var(--text);
      border-radius: 50%;
      box-shadow: 0 8px 18px rgba(30, 37, 43, 0.18);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }}
    .mini {{
      border-radius: 18px;
      background: #fff;
      border: 1px solid var(--line);
      padding: 16px;
    }}
    .mini span {{
      display: block;
      color: var(--muted);
      font-size: 0.84rem;
      margin-bottom: 6px;
    }}
    .mini strong {{
      font-size: 1.05rem;
    }}
    .note {{
      margin: 0;
      color: var(--muted);
      line-height: 1.7;
      font-size: 0.95rem;
    }}
    @media (max-width: 820px) {{
      .shell {{
        grid-template-columns: 1fr;
      }}
    }}
    @media (max-width: 560px) {{
      body {{
        padding: 14px;
      }}
      .hero, .form-card {{
        padding: 22px;
      }}
      .stats, .grid {{
        grid-template-columns: 1fr;
      }}
      .headline {{
        flex-direction: column;
      }}
      .actions > * {{
        width: 100%;
      }}
    }}
  </style>
</head>
<body>
  <main class="shell">
    <section class="card hero">
      <div class="eyebrow">Health Snapshot</div>
      <div>
        <h1>BMIチェッカー</h1>
        <p class="lead">身長と体重を入力すると、BMIの判定に加えて標準体重の目安レンジも表示します。入力してすぐ確認できる、軽いヘルスチェック用の画面です。</p>
      </div>
      <div class="stats">
        <div class="stat">
          <span>標準BMI</span>
          <strong>18.5 - 24.9</strong>
        </div>
        <div class="stat">
          <span>入力単位</span>
          <strong>cm / kg</strong>
        </div>
        <div class="stat">
          <span>用途</span>
          <strong>日々の確認用</strong>
        </div>
      </div>
    </section>
    <section class="card form-card">
      <form method="post" accept-charset="utf-8">
        <div class="field">
          <label for="height">身長(cm)</label>
          <input id="height" name="height" type="number" inputmode="decimal" min="0" step="0.1" value="{safe_height}" placeholder="例: 170" required>
        </div>
        <div class="field">
          <label for="weight">体重(kg)</label>
          <input id="weight" name="weight" type="number" inputmode="decimal" min="0" step="0.1" value="{safe_weight}" placeholder="例: 65" required>
        </div>
        <div class="actions">
          <button class="primary" type="submit">計算する</button>
          <button class="ghost" type="reset">クリア</button>
        </div>
      </form>
      <section class="result" aria-live="polite">
        <div class="headline">
          <div>
            <strong>{safe_bmi}</strong>
            <p>BMIスコア</p>
          </div>
          <div class="badge">{safe_result}</div>
        </div>
        <div class="meter" aria-hidden="true"></div>
        <div class="grid">
          <div class="mini">
            <span>標準体重の目安</span>
            <strong>{safe_low}kg - {safe_high}kg</strong>
          </div>
          <div class="mini">
            <span>現在の判定</span>
            <strong>{safe_result}</strong>
          </div>
        </div>
        <p class="note">{safe_advice}</p>
      </section>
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
            classification = classify_bmi(bmi)
            healthy_low, healthy_high = healthy_weight_range(height_m)
            self.send_html(
                render_page(
                    height=height,
                    weight=weight,
                    bmi_text=f"{bmi:.2f}",
                    result_text=classification["label"],
                    tone=classification["tone"],
                    meter_value=bmi_meter_percent(bmi),
                    healthy_low=healthy_low,
                    healthy_high=healthy_high,
                    advice=advice_message(bmi),
                )
            )
            return

        self.send_html(
            render_page(
                height=height,
                weight=weight,
                bmi_text="-",
                result_text="入力エラー",
                tone="danger",
                meter_value=0,
                healthy_low="-",
                healthy_high="-",
                advice="数値を正しく入力してください。身長と体重は0より大きい値が必要です。",
            )
        )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), AppHandler)
    print(f"Serving on http://0.0.0.0:{port}")
    server.serve_forever()
