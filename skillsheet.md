<!-- 転職ドラフトのレジュメ（job-draft/レジュメ - 転職ドラフト.html）から抽出。
     氏名・所在地・連絡先は元データにないため、追記してください。
     期間は転職ドラフトの「参加した年数 / 期間」に基づく目安です。 -->

# 氏名
Webエンジニア（フロントエンド / バックエンド）
所在地 · email · GitHub · ポートフォリオ

## 職務要約
2020年からWebエンジニアとして、フロントエンド・バックエンド・BFF・インフラまで一貫して担当。
TypeScript / Python / Next.js / FastAPI を中心に、業務システムのリプレイス、認証認可基盤、
EC、大規模データバッチの設計・開発・運用を経験しました。
ユーザーからのフィードバックを起点に、保守性・性能・ユーザビリティを改善することを強みとしています。

## スキル
**Languages** — **TypeScript**, **Python**, Kotlin, Rust, Ruby, C#, VB.NET, Dart, Elixir, Clojure, SQL, Lua
**Frontend** — **Next.js**, **React**, Vue.js, AngularJS, Vite
**Backend** — **FastAPI**, **Node.js**, Hono, Spring, Ruby on Rails, Shopify API
**Desktop / Windows** — .NET Framework, Win32 API, Windowsアプリ
**Auth** — OAuth 2.0 / OpenID Connect, BFF
**Database** — MySQL, PostgreSQL, Redis
**Infrastructure** — **AWS**, **Docker**, Google Cloud, Kubernetes, Ubuntu, Nginx, Ansible, AWS Amplify, iptables, KVM
**CI / Testing** — Vitest, Gauge, Gatling, Jenkins, Buildkite
**Practices** — 要件定義, 設計, アーキテクチャ設計, ADR, MVP, スクラム / アジャイル, リファクタリング, 性能改善, 運用・保守
**Network** — L3/L7アクセス制御, DoS/DDoS対策, 負荷分散
**AI** — GitHub Copilot, Claude（コード生成・レビュー・テスト・設計検討）

## 強み
- フロントエンドからバックエンド、BFF、インフラまで一貫して設計・実装できる
- 要件が不確定な立ち上げフェーズで、プロトタイプとMVPによって合意形成を進められる
- 性能・保守性の改善を数値で推進できる（例: 月次バッチを約4時間から1時間強へ短縮）
- ユーザーや現場のフィードバックを仕様・UIに反映し、継続利用されるプロダクトにつなげられる

## 職務経歴

### 社内用受注管理システムの開発 — 2025年 / 約2年
**役割:** フロントエンド / バックエンド ｜ **工程:** 要件定義・設計・コーディング・テスト
**Stack:** TypeScript, Python, Next.js, FastAPI, MySQL, AWS, Docker, Vitest

- 既存システムの拡張性・運用コスト・ユーザビリティ改善を目的としたリプレイスを担当。
- Next.js + TypeScript、FastAPI + Python、MySQL で再構築。Docker / AWS のステージング環境と Vitest の単体テストを整備。
- 72名・10チーム体制の中、7名チーム（アジャイルリーダー1名、開発6名）で機能開発。MVPの再定義と優先度付けで納期リスクに対応。
- ADRで設計判断を文書化し、チームの設計方針を統一。他チームとAPI仕様の調整や結合テストも推進。
- プロジェクト全体では納期遅延が発生したが、担当チームは計画的に開発を進め、設計品質・開発効率・テスト効率の改善に貢献。

### 認証認可システムと数理最適化アプリケーションの開発 — 2024年 / 約1年
**役割:** フロントエンド / バックエンド ｜ **工程:** 設計・コーディング・テスト
**Stack:** TypeScript, Next.js, Vite, FastAPI, Hono, Redis, OAuth, OpenID Connect, Google Cloud, Docker

- 数理最適化SaaSのフロントエンドと、社内複数サービス向け認証認可基盤のBFFを担当。
- Next.js / Vite + TypeScript でUIを実装。FastAPI / Hono でBFFを構築し、OAuth / OIDC による認証連携を実装。
- Redisをキャッシュ層に導入し、Docker on Google Cloud で運用。スクラムでスプリントレビューとプランニングを実施。
- セキュリティアドバイザーと連携して認証フローを設計。既存APIのバグ修正・リファクタリングも実施。
- 認証基盤は社内ログイン基盤として安定稼働。数理最適化サービスは凍結となったが、再開に向けたフロントエンド基盤を構築。

### 店舗設置型ECの開発 — 2023年 / 約半年
**役割:** フロントエンド / バックエンド ｜ **工程:** 要件定義・設計・コーディング・テスト
**Stack:** TypeScript, Python, Next.js, Shopify API, AWS Amplify, Docker, Git / GitHub

- 店舗設置型サイネージECを、エンジニア1名（+PdM1名）で要件定義からテストまで担当。
- Next.js + TypeScript、Python / Shopify API、AWS Amplify、Docker で構築。
- 要件変更が多い状況に対し、会議ごとに変更点と矛盾を整理。早期プロトタイプで画面イメージを共有し、合意形成を促進。
- 納品まで到達。顧客都合で凍結後も、次期開発の基盤となる要件・プロトタイプを提供。

### 某経済情報支援サービスの開発 — 2021年 / 2年以上
**役割:** フロントエンド / バックエンド ｜ **工程:** 要件定義・設計・コーディング・テスト・運用/保守
**Stack:** Kotlin, TypeScript, Rust, Ruby, Python, Dart, Elixir, Clojure, Spring, React, Node.js, Vue.js, Ruby on Rails, MySQL, PostgreSQL, AWS, Google Cloud, Kubernetes, Docker, Jenkins, Buildkite

- 経済情報支援サービスで、要件定義から運用・保守まで一貫して担当。エンジニア100名超の組織で、3〜8名のチームに所属。
- Kotlin / TypeScript / Rust / Ruby など多言語・多フレームワークで、多機能の実装とデータ取り込みバッチの開発・運用を担当。
- 月次数百万件のデータ取り込みバッチを再設計。サプライヤーごとの突合せ条件を整理し、並列処理を増やして実行時間を約4時間から1時間強（約1/3）に短縮。
- 複雑なロジックをリファクタリングし、ドキュメントを整備。新規メンバーのキャッチアップ時間を短縮。
- 本番反映の迅速化と安定稼働に貢献。保守性と開発体制の柔軟性を向上。

### チャットツールおよび音声解析ツールの開発 — 2020年 / 約1年
**役割:** バックエンド / その他 ｜ **工程:** 企画・要件定義・設計・コーディング・テスト・運用/保守
**Stack:** C#, VB.NET, .NET Framework, Win32 API, Windows

- 省庁内のコミュニケーション課題に対し、Windows向けチャットツールを単独で企画から運用・保守まで担当。
- サーバ構築・DB利用不可の制約下で、共有ディレクトリ上のファイルに履歴を保存。Gitのコミット管理を参考にメッセージ単位でファイル化し、履歴増加時の読み込み遅延を抑制。
- C# / VB.NET / .NET Framework / Win32 API で実装。音声解析ツールでは音声ファイルの再生機能を担当。
- 非エンジニアメンバーへのプログラミング基礎教育と実装方針の引き継ぎを実施。
- コロナ禍の情報共有・勤務交代時の引き継ぎを効率化。規制解除後も利用が継続。

### 負荷軽減システムの研究（大学） — 2016年 / 2年以上
**役割:** バックエンド / ネットワーク ｜ **工程:** 企画・要件定義・設計・コーディング・テスト
**Stack:** Lua, Ruby, Nginx, Haka, Gatling, Ruby on Rails, PostgreSQL, Ansible, KVM, iptables, Ubuntu

- アクセス集中やDoS/DDoSによる過負荷を防ぐ、L3/L7ハイブリッド負荷軽減システムを研究開発。
- Nginx + Lua でL7のHTTPリクエスト制御、iptablesでL3のパケットフィルタリングを実装。ホワイトリストとCookieを組み合わせ、IP単位のレート制御を実現。
- Ruby on Rails / PostgreSQL / Ansible / Gatling で検証環境を構築し、負荷試験で有効性を確認。
- 過負荷時の安定稼働を実験的に実証。サーバリソース使用量を抑えつつ、不正アクセスを効率的に遮断。

## 学歴
大学院（修士課程）情報工学 — 2019年修了
- 学生時代からLinux / CUI環境で開発。研究室のネットワーク構築や、2000人規模勉強会のネットワーク環境構築に従事。

## その他
- **生成AI:** 日常的な情報収集・業務活用、GitHub Copilotによるコード補完、Claude等によるコード生成・レビュー・テスト・デバッグ。
- **希望職種:** バックエンドエンジニア / フロントエンドエンジニア
- **外国語:** なし
