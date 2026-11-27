# 文化祭ヘルプボード

文化祭を準備する高校生のための掲示板です。募集・貸し借り・質問の投稿を、キーワードや受付状況で絞り込めます。

- [公開掲示板](https://bunkasai-help-board-rk.azurewebsites.net/)
- [静的デモ](https://bunkasai-help-board-rk.azurewebsites.net/demo/)

## ローカルで起動

静的デモは Python の簡易サーバーで開けます。

```sh
python3 -m http.server 8000 --directory site
```

Flask 版は画像付き投稿を試せます。ローカルでは SQLite の `instance/board.sqlite` に保存します。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flask --app 'app:create_app()' run
```

## Azure App Service

Linux の Python ランタイムを使用します。起動コマンドは `bash startup.sh` です。GitHub Actions で Python の依存パッケージを同梱し、App Service でのビルド設定は無効にします。静的デモは `/demo/` で表示できます。

Azure Storage を使う場合は、App Service の環境変数 `BOARD_STORAGE_ACCOUNT` にストレージアカウント名を設定します。App Service のマネージド ID に `BoardPosts` テーブルとプライベートな `post-images` コンテナーへのデータアクセス権を付与します。画像は Flask を経由して表示します。

## テスト

```sh
node --test tests/board.test.mjs
python -m unittest discover -s tests
```
