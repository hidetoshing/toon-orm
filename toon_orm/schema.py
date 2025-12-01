from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Type


@dataclass
class ToonField:
    name: str
    py_type: Type[Any]
    nullable: bool = False
    primary_key: bool = False
    default: Optional[Any] = None

    def toon_type(self) -> str:
        mapping = {
            int: "int32",
            float: "float64",
            str: "string",
            bool: "bool",
            dict: "object",
            list: "array",
        }
        if self.py_type in mapping:
            return mapping[self.py_type]
        # nested dataclass / BaseModel fallback
        return getattr(self.py_type, "__name__", "object")


@dataclass
class ToonIndex:
    fields: Iterable[str]
    name: Optional[str] = None
    unique: bool = False

    def resolved_name(self, table: str) -> str:
        return self.name or f"idx_{table}_{'_'.join(self.fields)}"


@dataclass
class Relation:
    target: Type[Any]
    local_key: str
    remote_key: str
    name: Optional[str] = None

    def resolved_name(self) -> str:
        return self.name or f"rel_{self.local_key}_to_{self.target.__name__}.{self.remote_key}"


@dataclass
class ToonSchema:
    model: Type[Any]
    fields: List[ToonField]
    indexes: List[ToonIndex] = field(default_factory=list)
    relations: List[Relation] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model.__name__,
            "fields": [
                {
                    "name": f.name,
                    "type": f.toon_type(),
                    "nullable": f.nullable,
                    "primary_key": f.primary_key,
                    "default": f.default,
                }
                for f in self.fields
            ],
            "indexes": [
                {
                    "name": idx.name,
                    "fields": list(idx.fields),
                    "unique": idx.unique,
                }
                for idx in self.indexes
            ],
            "relations": [
                {
                    "name": rel.resolved_name(),
                    "target": rel.target.__name__,
                    "local_key": rel.local_key,
                    "remote_key": rel.remote_key,
                }
                for rel in self.relations
            ],
        }


class SchemaBuilder:
    @staticmethod
    def from_model(model: Type[Any]) -> ToonSchema:
        annotations = getattr(model, "__annotations__", {})
        fields: List[ToonField] = []
        for name, py_type in annotations.items():
            metadata = getattr(model, name, None)
            if isinstance(metadata, ToonField):
                tf = ToonField(
                    name=name,
                    py_type=metadata.py_type or py_type,
                    nullable=metadata.nullable,
                    primary_key=metadata.primary_key,
                    default=metadata.default,
                )
            else:
                tf = ToonField(name=name, py_type=py_type)
            fields.append(tf)

        indexes = getattr(model, "__indexes__", [])
        relations = getattr(model, "__relations__", [])
        return ToonSchema(model=model, fields=fields, indexes=list(indexes), relations=list(relations))

    @staticmethod
    def generate_ddl(schema: ToonSchema) -> str:
        cols = []
        for f in schema.fields:
            col_type = SchemaBuilder.sqlite_type(f)
            constraints = []
            if f.primary_key:
                constraints.append("PRIMARY KEY")
            if not f.nullable:
                constraints.append("NOT NULL")
            default_clause = f" DEFAULT {SchemaBuilder.default_clause(f.default)}" if f.default is not None else ""
            cols.append(f"{f.name} {col_type} {' '.join(constraints)}{default_clause}")
        column_sql = ",\n    ".join(cols)
        return f"CREATE TABLE IF NOT EXISTS {schema.model.__name__.lower()} (\n    {column_sql}\n);"

    @staticmethod
    def sqlite_type(field: ToonField) -> str:
        if field.py_type in (int, bool):
            return "INTEGER"
        if field.py_type is float:
            return "REAL"
        if field.py_type in (dict, list):
            return "TEXT"
        return "TEXT"

    @staticmethod
    def default_clause(value: Any) -> str:
        if isinstance(value, str):
            return f"'{value}'"
        if isinstance(value, bool):
            return "1" if value else "0"
        return str(value)
