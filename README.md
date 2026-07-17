# ソフトテニスサークル練習管理 (最終課題)

第3課題の設計をフィードバックに基づき改訂し、Flask + SQLite3で実装したWebアプリ。
設計の変更点は `../改訂設計レポート.md` を参照。

## セットアップ

```
pip install flask
python -c "import sqlite3; c=sqlite3.connect('softtennis.db'); c.executescript(open('schema.sql',encoding='utf-8').read()); c.executescript(open('seed.sql',encoding='utf-8').read()); c.commit()"
python app.py
```

ブラウザで http://127.0.0.1:5000/ を開く。

## 構成

- `schema.sql` / `seed.sql` : DBスキーマとテストデータ
- `database.py` : DB接続、キャンセル判定を確定する`finalize_due_practices`
- `app.py` : Flaskルーティング
- `templates/` : Jinja2テンプレート
- `static/style.css` : スタイル
