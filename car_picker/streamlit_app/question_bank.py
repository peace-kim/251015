from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .i18n import LANG_EN, LANG_KO, format_answer


@dataclass(frozen=True)
class CarRecord:
    id: str
    file: str
    files: Tuple[str, ...]
    make: Dict[str, str]
    model: Dict[str, str]
    year: int
    meta: Dict[str, object]


class QuestionBank:
    def __init__(self, records: Sequence[CarRecord], seed: Optional[int] = None):
        if not records:
            raise ValueError("No records provided to QuestionBank.")
        self._records: Tuple[CarRecord, ...] = tuple(records)
        self._rng = random.Random(seed)
        self._records_by_id: Dict[str, CarRecord] = {record.id: record for record in self._records}
        self._by_make: Dict[str, List[CarRecord]] = {}
        self._by_model: Dict[Tuple[str, str], List[CarRecord]] = {}
        for record in self._records:
            make_key = record.make.get("key")
            model_key = record.model.get("key")
            if make_key:
                self._by_make.setdefault(make_key, []).append(record)
            if make_key and model_key:
                self._by_model.setdefault((make_key, model_key), []).append(record)

    @property
    def size(self) -> int:
        return len(self._records)

    @classmethod
    def from_manifest(cls, manifest_path: Path, seed: Optional[int] = None) -> "QuestionBank":
        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest file not found: {manifest_path}")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        records = [
            CarRecord(
                id=item["id"],
                file=item["file"],
                files=tuple(item.get("files") or [item["file"]]),
                make=item["make"],
                model=item["model"],
                year=item["year"],
                meta=item.get("meta", {}),
            )
            for item in data
        ]
        return cls(records, seed=seed)

    def get_question(self, exclude_ids: Optional[Set[str]] = None) -> Dict[str, object]:
        exclude_ids = exclude_ids or set()
        candidates = [record for record in self._records if record.id not in exclude_ids]
        if not candidates:
            raise ValueError("No available records to create a new question.")
        correct_record = self._rng.choice(candidates)
        options = self._select_options(correct_record)
        option_payload = []
        for record in options:
            option_payload.append(
                {
                    "id": record.id,
                    "labels": {
                        LANG_KO: format_answer(record.make, record.model, record.year, LANG_KO),
                        LANG_EN: format_answer(record.make, record.model, record.year, LANG_EN),
                    },
                }
            )
        self._rng.shuffle(option_payload)
        image_choice = self._rng.choice(correct_record.files)
        return {
            "question_id": correct_record.id,
            "image": image_choice,
            "options": option_payload,
            "correct_id": correct_record.id,
            "make_key": correct_record.make.get("key"),
            "model_key": correct_record.model.get("key"),
            "year": correct_record.year,
        }

    def _select_options(self, correct: CarRecord) -> List[CarRecord]:
        distractors = self._ranked_distractors(correct)
        if len(distractors) < 9:
            raise ValueError("Not enough distractors to build a full question.")
        chosen = distractors[:9] + [correct]
        self._rng.shuffle(chosen)
        return chosen

    def _ranked_distractors(self, correct: CarRecord) -> List[CarRecord]:
        scores: List[Tuple[float, CarRecord]] = []
        for record in self._records:
            if record.id == correct.id:
                continue
            score = self._compute_similarity_score(correct, record)
            scores.append((score, record))
        scores.sort(key=lambda item: item[0])
        return [record for _, record in scores]

    def _compute_similarity_score(self, target: CarRecord, candidate: CarRecord) -> float:
        score = 0.0
        if candidate.make.get("key") != target.make.get("key"):
            score += 10.0
        if candidate.model.get("key") != target.model.get("key"):
            score += 5.0
        year_diff = abs(candidate.year - target.year)
        score += min(year_diff, 10)
        score += self._rng.random()
        return score
