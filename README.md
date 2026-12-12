# skillsheet

職務経歴の単一ソース（YAML）から、Markdown / HTML / PDF / Word / Excel を生成します。

## 構成

| ファイル | 役割 |
|---|---|
| `skillsheet.yaml` | **唯一の編集元**（プロフィール・スキル・職務経歴） |
| `dist/skillsheet.md` | 生成物（GitHub・求人サイト貼り付け用） |
| `dist/skillsheet.html` | 生成物（ブラウザ表示用） |
| `dist/summary.html` | 生成物（経験年数・URL・アピール・好きな技術・アウトプット・経験技術・職務経歴サマリの1枚要約） |
| `dist/index.html` | 生成物（GitHub Pages 公開用・氏名なし。`--public` で生成） |
| `dist/skillsheet.pdf` | 生成物（A4 / 6ページ） |
| `dist/skillsheet.docx` | 生成物（Word。提出・編集用） |
| `dist/skillsheet.xlsx` | 生成物（Excel。項目の取捨選択・転記用） |
| `scripts/render.py` | レンダラー |
| `pyproject.toml` | プロジェクト設定・依存関係 |
| `requirements.txt` | Python 依存関係（pip 用） |
| `skillsheet.template.md` | 以前の英語テンプレート（参考・未使用） |

## 使い方

1. `skillsheet.yaml` を編集する
2. レンダリングする

```sh
python3 scripts/render.py
```

3. `dist/` 配下の PDF / Word / Excel を確認する

一部だけ生成する場合:

```sh
python3 scripts/render.py --html-only   # Markdown + HTML のみ
python3 scripts/render.py --no-docx     # Word をスキップ
python3 scripts/render.py --no-xlsx     # Excel をスキップ
python3 scripts/render.py --public      # 氏名なしの dist/index.html も生成（GitHub Pages 用）
```

`dist/skillsheet.html` / PDF / Word / Excel には氏名が入り、
`dist/index.html` と `dist/summary.html` は氏名を除いた公開用ページになります。

## summary.html について

`python3 scripts/render.py` を実行すると `dist/summary.html` も常に生成されます。
転職・共有用の1枚要約ページで、氏名は含まれません（`profile.title` を見出しに使用）。
次の項目を `skillsheet.yaml` から自動生成します。

| 項目 | ソース |
|---|---|
| 経験年数（エンジニア歴 / 総経験期間 / プロジェクト数 / 経験技術数） | `experience` の `start` / `end` から自動計算 |
| URL（GitHub / Portfolio / Qiita / LinkedIn など） | `profile.github` / `profile.portfolio` / `profile.links` |
| アピールポイント | `strengths` |
| 好きな技術・こと | `likes`（文字列、または `{label, url}` のリスト） |
| アウトプット（記事・制作物・登壇など） | `outputs`（`label` / `url` / `description` のリスト） |
| 経験技術 | `skills`（`emphasis` で太字化）＋ 各プロジェクトの `stack`（使用プロジェクト数をバッジ表示） |
| 職務経歴サマリ | `summary` ＋ `experience`（期間・役割・使用技術・主な成果を一覧化） |

### 経験年数の計算ルール

- **エンジニア歴**: `professional: false` でないプロジェクトの開始〜終了の合計月数。
  現在は大学の研究（`負荷軽減システムの研究（大学）`）が `professional: false` です。
- **総経験期間**: 研究を含む全プロジェクトの開始〜終了。
- `end` が未記入の場合は今日の年月を基準に「現在」として計算します。

## 必要環境

- Python 3
- PDF 生成: Google Chrome / Chromium（`google-chrome-stable` などを自動検出）
- Word / Excel 生成: `python-docx`, `openpyxl`

依存関係は venv に入れるのがおすすめです。

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/render.py
```

`pyproject.toml` から入れる場合:

```sh
.venv/bin/pip install -e .
```

Word / Excel のライブラリが見つからない場合、その形式だけスキップして他の生成物は出力します。

## GitHub Pages で公開する

`.github/workflows/pages.yml` が、`master` / `main` への push 時に
`skillsheet.yaml` から HTML を生成し、`tenne2am/tenne2am.github.io` リポジトリへ
`index.html` としてデプロイします。

### 前提

- 公開先リポジトリ: `tenne2am/tenne2am.github.io`（public）
- `tenne2am/skillsheet` の Actions secret: `WRITE_TO_GITHUB_IO`
  - `tenne2am.github.io` に対する Contents: Read and write 権限の PAT

### 手順

1. このリポジトリへ push する（または Actions から手動実行）
2. `Deploy skillsheet to tenne2am.github.io` ワークフローが完了するのを確認する
3. `tenne2am.github.io` の **Settings → Pages** で Source が
   **Deploy from a branch** / `main` / `/ (root)` になっていることを確認する

公開URL:

```text
https://tenne2am.github.io/
```

> 公開前に `skillsheet.yaml` の氏名・連絡先を確認してください。
> 公開されるのは生成された `index.html` です。ソースの YAML / Markdown / PDF は
> この `skillsheet` リポジトリ側の公開設定に従います。

## 編集時の注意

- `dist/` 配下は生成物です。直接編集せず、`skillsheet.yaml` を変更してください。
- 氏名・所在地・連絡先は `profile` に記入してください。
- `emphasis` に列挙した技術は、Markdown / HTML で太字になります。
- `likes`（好きな技術・こと）と `outputs`（アウトプット）は `dist/summary.html` の
  「好きな技術・こと」「アウトプット」セクションに出力されます。
- 各プロジェクトに `professional: false` を付けると、その期間は summary.html の
  「エンジニア歴」から除外されます（「総経験期間」には含まれます）。
- 期間は `スキルシート_tone.xlsx - スキルシート（開発系）.pdf` の記載（開始年月〜終了年月）に基づいています。
  各プロジェクトの `start` / `end` / `duration` を編集すると、`2025年5月〜2026年10月（1年6ヶ月）` のように出力されます。
- 各プロジェクトは `team`（チーム規模・構成）、`background`（背景）、`issues`（課題）、
  `architecture`（アーキテクチャ）、`improvements`（取り組み・改善）、`appeal`（アピール）、
  `results`（成果・価値）を箇条書きで記述できます。空の項目は出力されません。
