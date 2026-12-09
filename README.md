# skillsheet

職務経歴の単一ソース（YAML）から、Markdown / HTML / PDF を生成します。

## 構成

| ファイル | 役割 |
|---|---|
| `skillsheet.yaml` | **唯一の編集元**（プロフィール・スキル・職務経歴） |
| `skillsheet.md` | 生成物（GitHub・求人サイト貼り付け用） |
| `dist/skillsheet.html` | 生成物（ブラウザ表示用） |
| `dist/skillsheet.pdf` | 生成物（A4 / 3ページ） |
| `scripts/render.py` | レンダラー |
| `skillsheet.template.md` | 以前の英語テンプレート（参考・未使用） |

## 使い方

1. `skillsheet.yaml` を編集する
2. レンダリングする

```sh
python3 scripts/render.py
```

3. `dist/skillsheet.pdf` を確認する

HTML だけ生成する場合:

```sh
python3 scripts/render.py --html-only
```

## 必要環境

- Python 3 + PyYAML
- PDF 生成: Google Chrome / Chromium（`google-chrome-stable` などを自動検出）

## 編集時の注意

- `skillsheet.md` と `dist/` は生成物です。直接編集せず、`skillsheet.yaml` を変更してください。
- 氏名・所在地・連絡先は `profile` に記入してください。
- `emphasis` に列挙した技術は、Markdown / HTML で太字になります。
- 期間は転職ドラフトの「参加した年数 / 期間」に基づく目安です。
