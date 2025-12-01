import unittest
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


class TestSQLiteToonBackend(unittest.TestCase):
    def setUp(self):
        self.backend = SQLiteToonBackend(":memory:")
        self.backend.register(User)
        self.backend.register(Post)

    def tearDown(self):
        self.backend.close()

    def test_insert_select_and_join(self):
        profile = Profile(bio="Graph DB", twitter="@toon")
        with self.backend.transaction():
            self.backend.insert(User(id=1, name="toon", profile=profile))
            self.backend.insert(Post(id=1, user_id=1, title="hello", body="world"))

        users = self.backend.select(User, {"name": "toon"})
        self.assertEqual(len(users), 1)
        self.assertIsInstance(users[0].profile, Profile)
        self.assertEqual(users[0].profile.twitter, "@toon")

        joined = self.backend.join(Post, User, Post.__relations__[0])
        self.assertEqual(len(joined), 1)
        self.assertEqual(joined[0]["left"].title, "hello")
        self.assertEqual(joined[0]["right"].name, "toon")

    def test_schema_dict_contains_indexes_and_relations(self):
        schema = User.schema().to_dict()
        self.assertEqual(schema["model"], "User")
        self.assertEqual(schema["indexes"][0]["fields"], ["name"])
        self.assertTrue(schema["indexes"][0]["unique"])

        post_schema = Post.schema().to_dict()
        self.assertEqual(post_schema["relations"][0]["target"], "User")
        self.assertEqual(post_schema["relations"][0]["local_key"], "user_id")


if __name__ == "__main__":
    unittest.main()
