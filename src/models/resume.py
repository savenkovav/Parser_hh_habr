from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass
class ResumeRecord:
    platform: str
    resume_id: str
    url: str
    title: str = ""
    candidate_name: str = ""
    location: str = ""
    age: str = ""
    salary: str = ""
    experience: str = ""
    updated_at: str = ""
    dynamic_fields: Dict[str, str] = field(default_factory=dict)

    @property
    def unique_key(self) -> str:
        return f"{self.platform}:{self.resume_id}"
