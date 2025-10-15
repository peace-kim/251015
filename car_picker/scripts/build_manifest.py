import json
import re
from collections import defaultdict
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
YEAR_PATTERN = re.compile(r"^(19|20)\d{2}$")
VALID_YEAR_RANGE = range(1980, 2031)

MAKE_TRANSLATIONS_KO = {
    "acura": "아큐라",
    "alfa romeo": "알파 로메오",
    "aston martin": "애스턴마틴",
    "audi": "아우디",
    "bmw": "BMW",
    "bentley": "벤틀리",
    "buick": "뷰익",
    "cadillac": "캐딜락",
    "chevrolet": "쉐보레",
    "chrysler": "크라이슬러",
    "dodge": "닷지",
    "ferrari": "페라리",
    "fiat": "피아트",
    "ford": "포드",
    "genesis": "제네시스",
    "gmc": "GMC",
    "honda": "혼다",
    "hyundai": "현대",
    "infiniti": "인피니티",
    "jaguar": "재규어",
    "jeep": "지프",
    "kia": "기아",
    "lamborghini": "람보르기니",
    "land rover": "랜드로버",
    "lexus": "렉서스",
    "lincoln": "링컨",
    "lotus": "로터스",
    "maserati": "마세라티",
    "mazda": "마쯔다",
    "mclaren": "맥라렌",
    "mercedes-benz": "메르세데스-벤츠",
    "mini": "미니",
    "mitsubishi": "미쓰비시",
    "nissan": "닛산",
    "polestar": "폴스타",
    "porsche": "포르쉐",
    "ram": "램",
    "rolls-royce": "롤스로이스",
    "scion": "사이언",
    "smart": "스마트",
    "subaru": "스바루",
    "tesla": "테슬라",
    "toyota": "토요타",
    "volkswagen": "폭스바겐",
    "volvo": "볼보",
}

DRIVETRAIN_VALUES = {"FWD", "RWD", "AWD", "4WD"}
BODY_STYLE_VALUES = {
    "SEDAN",
    "SUV",
    "WAGON",
    "COUPE",
    "HATCHBACK",
    "CONVERTIBLE",
    "PICKUP",
    "MINIVAN",
    "VAN",
    "4DR",
    "2DR",
}


def normalize_key(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.lower())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned


def humanize_value(value: str) -> str:
    if not value:
        return value
    if value.isupper():
        return value if len(value) <= 3 else value.title()
    return value


@dataclass
class ManifestRecord:
    id: str
    file: str
    files: List[str]
    make: Dict[str, str]
    model: Dict[str, str]
    year: int
    meta: Dict[str, Optional[str]]

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


class ManifestBuilder:
    def __init__(self, data_dir: Path, manifest_path: Path):
        self.data_dir = data_dir
        self.manifest_path = manifest_path
        self.records: Dict[Tuple[str, str, int], ManifestRecord] = {}
        self.seen_files: Set[str] = set()
        self.stats = defaultdict(int)

    def build(self) -> List[ManifestRecord]:
        if not self.data_dir.exists():
            raise FileNotFoundError(f"Data directory not found: {self.data_dir}")

        for path in self.data_dir.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in SUPPORTED_EXTS:
                self.stats["skipped_unsupported_ext"] += 1
                continue
            relative = path.relative_to(self.manifest_path.parent).as_posix()
            if relative in self.seen_files:
                self.stats["skipped_duplicate_path"] += 1
                continue
            self.seen_files.add(relative)
            parsed = self.parse_filename(path.stem)
            if not parsed:
                self.stats["skipped_unparsed"] += 1
                continue
            make_key, make_label_en, model_key, model_label_en, year, meta = parsed
            manifest_key = (make_key, model_key, year)
            make_label_ko = MAKE_TRANSLATIONS_KO.get(make_key, make_label_en)

            record = self.records.get(manifest_key)
            if record:
                if relative not in record.files:
                    record.files.append(relative)
                continue

            record_id = f"{make_key}-{model_key}-{year}"
            new_record = ManifestRecord(
                id=record_id,
                file=relative,
                files=[relative],
                make={
                    "key": make_key,
                    "label_en": make_label_en,
                    "label_ko": make_label_ko,
                },
                model={
                    "key": model_key,
                    "label_en": model_label_en,
                    "label_ko": model_label_en,
                },
                year=year,
                meta=meta,
            )
            self.records[manifest_key] = new_record
            self.stats["parsed_ok"] += 1

        return list(self.records.values())

    @staticmethod
    def parse_filename(stem: str) -> Optional[Tuple[str, str, str, str, int, Dict[str, Optional[str]]]]:
        tokens = stem.split("_")
        if len(tokens) < 3:
            return None

        make_raw = tokens[0]
        year_idx = ManifestBuilder._find_year_index(tokens[1:])
        if year_idx is None:
            return None
        year_token = tokens[1 + year_idx]
        year = int(year_token)
        if year not in VALID_YEAR_RANGE:
            return None

        model_tokens = tokens[1 : 1 + year_idx]
        if not model_tokens:
            return None

        make_label_en = humanize_value(ManifestBuilder._split_camel(make_raw))
        make_key = normalize_key(make_label_en)

        model_label_en = humanize_value(" ".join(ManifestBuilder._split_camel(tok) for tok in model_tokens).strip())
        model_key = normalize_key(model_label_en)

        tail_tokens = tokens[2 + year_idx :]
        meta = ManifestBuilder._extract_meta(tail_tokens)
        return make_key, make_label_en, model_key, model_label_en, year, meta

    @staticmethod
    def _find_year_index(tokens: List[str]) -> Optional[int]:
        for idx, token in enumerate(tokens):
            if YEAR_PATTERN.match(token):
                return idx
        return None

    @staticmethod
    def _split_camel(value: str) -> str:
        if not value:
            return value
        parts = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)|\d+", value)
        return " ".join(parts) if parts else value

    @staticmethod
    def _extract_meta(tokens: List[str]) -> Dict[str, Optional[str]]:
        meta: Dict[str, Optional[str]] = {"drivetrain": None, "body_style": None, "doors": None}
        for token in tokens:
            upper = token.upper()
            if upper in DRIVETRAIN_VALUES and meta["drivetrain"] is None:
                meta["drivetrain"] = upper
                continue
            if upper in BODY_STYLE_VALUES and meta["body_style"] is None:
                meta["body_style"] = upper
                continue
            if upper.endswith("DR") and meta["doors"] is None:
                meta["doors"] = upper
                continue
        if tokens:
            meta["raw_tokens"] = tokens
        return meta


def save_manifest(records: List[ManifestRecord], manifest_path: Path) -> None:
    data = [record.to_dict() for record in sorted(records, key=lambda r: (r.make["key"], r.model["key"], r.year))]
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    manifest_path = root / "manifest.json"

    builder = ManifestBuilder(data_dir=data_dir, manifest_path=manifest_path)
    records = builder.build()
    save_manifest(records, manifest_path)

    stats_lines = [f"Manifest generated with {len(records)} unique entries."]
    for key, value in sorted(builder.stats.items()):
        stats_lines.append(f"{key}: {value}")
    report = "\n".join(stats_lines)
    print(report)


if __name__ == "__main__":
    main()
