from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterable, List, Optional, Type

from .model import BaseModel
from .schema import Relation, SchemaBuilder, ToonIndex, ToonSchema


class Transaction:
    def __init__(self, connection: sqlite3.Connection, owner: "SQLiteToonBackend"):
        self.connection = connection
        self.owner = owner

    def __enter__(self):
        self.owner._in_transaction = True
        self.connection.execute("BEGIN")
        return self.connection

    def __exit__(self, exc_type, exc, tb):
        if exc:
            self.connection.execute("ROLLBACK")
        else:
            self.connection.execute("COMMIT")
        self.owner._in_transaction = False
        return False


class SQLiteToonBackend:
    def __init__(self, path: str = ":memory:"):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self._in_transaction = False

    @contextmanager
    def transaction(self):
        with Transaction(self.connection, self) as conn:
            yield conn

    def register(self, model: Type[BaseModel]):
        schema = model.schema()
        ddl = SchemaBuilder.generate_ddl(schema)
        self.connection.execute(ddl)
        for index in schema.indexes:
            idx_name = index.resolved_name(model.__name__.lower())
            cols = ", ".join(index.fields)
            unique = "UNIQUE" if index.unique else ""
            self.connection.execute(
                f"CREATE {unique} INDEX IF NOT EXISTS {idx_name} ON {model.__name__.lower()} ({cols})"
            )
        if not self._in_transaction:
            self.connection.commit()

    def insert(self, model: BaseModel) -> None:
        schema = model.schema()
        data = model.to_record()
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        values = list(data.values())
        sql = f"INSERT INTO {schema.model.__name__.lower()} ({columns}) VALUES ({placeholders})"
        self.connection.execute(sql, values)
        if not self._in_transaction:
            self.connection.commit()

    def select(self, model: Type[BaseModel], where: Optional[Dict[str, Any]] = None) -> List[BaseModel]:
        schema = model.schema()
        sql = f"SELECT * FROM {schema.model.__name__.lower()}"
        params: List[Any] = []
        if where:
            clause = " AND ".join([f"{k} = ?" for k in where.keys()])
            sql += f" WHERE {clause}"
            params.extend(where.values())
        cursor = self.connection.execute(sql, params)
        rows = cursor.fetchall()
        results = []
        for row in rows:
            data = dict(row)
            results.append(model.from_record(data))
        return results

    def join(self, left: Type[BaseModel], right: Type[BaseModel], relation: Relation) -> List[Dict[str, Any]]:
        left_table = left.__name__.lower()
        right_table = right.__name__.lower()
        sql = (
            f"SELECT {left_table}.*, {right_table}.* FROM {left_table} "
            f"JOIN {right_table} ON {left_table}.{relation.local_key} = {right_table}.{relation.remote_key}"
        )
        cursor = self.connection.execute(sql)
        rows = cursor.fetchall()
        results = []
        for row in rows:
            left_data = {k: row[k] for k in row.keys() if k in left.__annotations__}
            right_data = {k: row[k] for k in row.keys() if k in right.__annotations__}
            results.append({"left": left.from_record(left_data), "right": right.from_record(right_data)})
        return results

    def close(self):
        self.connection.close()
