from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional


class FieldType:
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    CHECKBOX = "checkbox"
    SIGNATURE = "signature"

    CHOICES = [TEXT, NUMBER, DATE, CHECKBOX, SIGNATURE]


@dataclass
class BBox:
    x: float = 0
    y: float = 0
    width: float = 100
    height: float = 40

    def to_dict(self) -> dict:
        return {"x": self.x, "y": self.y, "width": self.width, "height": self.height}

    @classmethod
    def from_dict(cls, data: dict) -> BBox:
        return cls(x=data.get("x", 0), y=data.get("y", 0),
                   width=data.get("width", 100), height=data.get("height", 40))


@dataclass
class FormField:
    id: str = field(default_factory=lambda: f"field_{uuid.uuid4().hex[:8]}")
    name: str = ""
    type: str = FieldType.TEXT
    bbox: BBox = field(default_factory=BBox)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "type": self.type, "bbox": self.bbox.to_dict()}

    @classmethod
    def from_dict(cls, data: dict) -> FormField:
        return cls(
            id=data.get("id", f"field_{uuid.uuid4().hex[:8]}"),
            name=data.get("name", ""),
            type=data.get("type", FieldType.TEXT),
            bbox=BBox.from_dict(data.get("bbox", {})),
        )


@dataclass
class FormTemplate:
    template_name: str = "untitled"
    template_image: str = ""
    original_image_width: int = 0
    original_image_height: int = 0
    fields: list[FormField] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "template_name": self.template_name,
            "template_image": self.template_image,
            "original_image_width": self.original_image_width,
            "original_image_height": self.original_image_height,
            "fields": [f.to_dict() for f in self.fields],
        }

    @classmethod
    def from_dict(cls, data: dict) -> FormTemplate:
        return cls(
            template_name=data.get("template_name", "untitled"),
            template_image=data.get("template_image", ""),
            original_image_width=data.get("original_image_width", 0),
            original_image_height=data.get("original_image_height", 0),
            fields=[FormField.from_dict(f) for f in data.get("fields", [])],
        )

    def save(self, filepath: str | Path) -> None:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, filepath: str | Path) -> FormTemplate:
        filepath = Path(filepath)
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    def get_field_by_name(self, name: str) -> Optional[FormField]:
        for f in self.fields:
            if f.name == name:
                return f
        return None

    def get_field_by_id(self, field_id: str) -> Optional[FormField]:
        for f in self.fields:
            if f.id == field_id:
                return f
        return None
