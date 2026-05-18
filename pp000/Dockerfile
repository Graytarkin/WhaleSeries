# 最新の安定版Python 3.13の軽量イメージを使用
FROM python:3.13-slim

# 作業ディレクトリをコンテナ内に設定
WORKDIR /app

# コンテナ内にPython仮想環境(venv)を作成
RUN python -m venv /opt/venv

# 仮想環境をデフォルトの実行パスに設定（環境変数の更新）
ENV PATH="/opt/venv/bin:$PATH"

# コンテナ起動時に起動するコマンド（例としてインタラクティブシェルを指定）
CMD ["bash"]
