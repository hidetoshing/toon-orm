# toon-orm

Python 製の TOON データフォーマット向けネイティブ ORM プロトタイプです。SQLite バックエンドでの永続化・インデックス・トランザクション・リレーションを備え、ネストオブジェクトも扱えます。

## 特徴
- Python 型から TOON スキーマへの変換 (`ToonSchema`)
- SQLite 上でのハイブリッド TOON ストレージ (`SQLiteToonBackend`)
- 複数列インデックス (`ToonIndex`) と高速検索
- トランザクション API (`backend.transaction()` コンテキストマネージャ)
- ネストオブジェクトや埋め込みドキュメントを JSON として保持
- relation 情報を使ったシンプルな JOIN 取得

## クイックスタート
```python
from dataclasses import dataclass
from toon_orm import BaseModel, SQLiteToonBackend, ToonIndex, Relation

# モデル定義
@dataclass
class Profile:
    bio: str
    twitter: str

class User(BaseModel):
    id: int
    name: str
    profile: dict
    __indexes__ = [ToonIndex(["name"], unique=True)]

class Post(BaseModel):
    id: int
    user_id: int
    title: str
    body: str
    __relations__ = [Relation(target=User, local_key="user_id", remote_key="id")]

# バックエンド初期化とテーブル生成
backend = SQLiteToonBackend(":memory:")
backend.register(User)
backend.register(Post)

# トランザクションを伴う保存
with backend.transaction():
    backend.insert(User(id=1, name="toon", profile={"bio": "Graph DB", "twitter": "@toon"}))
    backend.insert(Post(id=1, user_id=1, title="hello", body="world"))

# 検索と JOIN
authors = backend.select(User, where={"name": "toon"})
joined = backend.join(Post, User, Post.__relations__[0])
```

`examples/basic_usage.py` にも同内容の実行可能なスクリプトがあります。`python examples/basic_usage.py` で動作確認できます。

## スキーマ出力
```python
schema_dict = User.schema().to_dict()
```
TOON 互換のフィールド定義・インデックス・リレーション情報を辞書として取得できます。

## テスト
`python -m unittest discover -s tests` を実行すると簡単な統合テスト `tests/test_backend.py` が走り、挿入・検索・JOIN・スキーマ生成の動作を確認できます。
