# BMI計算機

Renderで公開しやすい、標準ライブラリだけで動く最小のPython Webアプリです。

## ファイル構成

- `app.py`
- `requirements.txt`
- `.gitignore`
- `README.md`

## ローカル実行

```bash
python app.py
```

ブラウザで `http://localhost:8000` を開きます。

## Renderで公開する手順

1. GitHubへこの一式をpushします。
2. Renderで `New +` → `Web Service` を選び、GitHubリポジトリを連携します。
3. 設定は以下にします。
   - Runtime: `Python`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python app.py`
4. デプロイ完了後、発行されたURLへアクセスします。

## 失敗時のヒント

- `PORT` に対応していないとRenderで起動失敗します。
- `127.0.0.1` 待受だと外部公開できないため、`0.0.0.0` で待受してください。
- Start Commandが `python app.py` になっているか確認してください。
- 文字化けする場合は、レスポンスの `Content-Type` とHTMLの `<meta charset="utf-8">` を確認してください。
