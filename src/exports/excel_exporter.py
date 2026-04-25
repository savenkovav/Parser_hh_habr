from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from openpyxl import Workbook

from src.models.resume import ResumeRecord


class ExcelExporter:
    BASE_COLUMNS = [
        "platform",
        "resume_id",
        "url",
        "title",
        "candidate_name",
        "location",
        "age",
        "salary",
        "experience",
        "updated_at",
    ]

    def export(self, records: Iterable[ResumeRecord], output_path: str) -> None:
        rows: List[ResumeRecord] = list(records)
        dynamic_keys = sorted(
            {key for r in rows for key in r.dynamic_fields.keys() if key.strip()}
        )

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "resumes"

        header = self.BASE_COLUMNS + dynamic_keys
        sheet.append(header)

        for record in rows:
            base_values = [
                record.platform,
                record.resume_id,
                record.url,
                record.title,
                record.candidate_name,
                record.location,
                record.age,
                record.salary,
                record.experience,
                record.updated_at,
            ]
            dynamic_values = [record.dynamic_fields.get(key, "") for key in dynamic_keys]
            sheet.append(base_values + dynamic_values)

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)
