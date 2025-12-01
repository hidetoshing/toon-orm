from __future__ import annotations

import json
from dataclasses import asdict, dataclass, is_dataclass
from typing import Any, Dict

from .schema import SchemaBuilder, ToonField, ToonSchema


class BaseModel:
    __indexes__ = []
    __relations__ = []

    def __init__(self, **kwargs):
        for name in getattr(self, "__annotations__", {}):
            setattr(self, name, kwargs.get(name))

    @classmethod
    def schema(cls) -> ToonSchema:
        return SchemaBuilder.from_model(cls)

    def to_record(self) -> Dict[str, Any]:
        record = {}
        for name, py_type in getattr(self, "__annotations__", {}).items():
            value = getattr(self, name)
            if is_dataclass(value):
                record[name] = json.dumps(asdict(value))
            elif hasattr(value, "to_record"):
                record[name] = json.dumps(value.to_record())
            elif isinstance(value, (dict, list)):
                record[name] = json.dumps(value)
            else:
                record[name] = value
        return record

    @classmethod
    def from_record(cls, data: Dict[str, Any]) -> "BaseModel":
        kwargs = {}
        for name, py_type in getattr(cls, "__annotations__", {}).items():
            raw = data.get(name)
            if raw is None:
                kwargs[name] = None
                continue
            if py_type in (dict, list):
                kwargs[name] = raw if isinstance(raw, (dict, list)) else json.loads(raw)
            elif hasattr(py_type, "__annotations__") and isinstance(raw, str):
                nested_dict = json.loads(raw)
                kwargs[name] = py_type(**nested_dict)
            else:
                kwargs[name] = raw
        return cls(**kwargs)


def field(py_type, **kwargs) -> ToonField:  # helper alias
    return ToonField(name="", py_type=py_type, **kwargs)


# convenience for nested dataclass definitions
@dataclass
class Embedded:
    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, payload: str):
        return cls(**json.loads(payload))
