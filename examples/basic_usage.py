"""
Simple example demonstrating Toon ORM features with SQLite backend.
Run with: python examples/basic_usage.py
"""
from dataclasses import dataclass

from toon_orm import BaseModel, Relation, SQLiteToonBackend, ToonIndex


@dataclass
class Profile:
    bio: str
    twitter: str


class User(BaseModel):
    id: int
    name: str
    profile: Profile

    __indexes__ = [ToonIndex(["name"], unique=True)]


class Post(BaseModel):
    id: int
    user_id: int
    title: str
    body: str

    __relations__ = [Relation(target=User, local_key="user_id", remote_key="id")]


if __name__ == "__main__":
    backend = SQLiteToonBackend()
    backend.register(User)
    backend.register(Post)

    with backend.transaction():
        backend.insert(User(id=1, name="toon", profile=Profile(bio="Graph DB", twitter="@toon")))
        backend.insert(Post(id=1, user_id=1, title="hello", body="world"))

    print("Schema:", User.schema().to_dict())
    print("Users:", backend.select(User, {"name": "toon"}))
    print("Join results:", backend.join(Post, User, Post.__relations__[0]))
