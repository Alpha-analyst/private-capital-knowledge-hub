"""Load the taxonomy, validate tags and build file names from the naming convention."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ["asset_class", "lifecycle", "region", "sector", "content_type", "themes"]


@dataclass
class Taxonomy:
    fields: dict
    naming: dict
    asset_codes: dict
    region_codes: dict

    def values(self, field: str) -> list[str]:
        return list(self.fields[field]["values"])

    def is_multi(self, field: str) -> bool:
        return bool(self.fields[field]["multi"])

    def keywords(self, field: str, value: str) -> list[str]:
        return [k.lower() for k in self.fields[field]["values"][value].get("keywords", [])]

    def validate(self, tags: dict) -> list[str]:
        """Return a list of problems with one record's tags (empty list = valid)."""
        errs = []
        for f in FIELDS:
            vals = tags.get(f) or []
            if isinstance(vals, str):
                vals = [v for v in vals.split(";") if v]
            if f in ("asset_class", "region", "content_type"):
                if len(vals) != 1:
                    errs.append(f"{f}: needs exactly one value, got {len(vals)}")
            if f in ("lifecycle", "sector") and not vals:
                errs.append(f"{f}: needs at least one value")
            for v in vals:
                if v not in self.fields[f]["values"]:
                    errs.append(f"{f}: '{v}' is not in the taxonomy")
        return errs

    def file_stem(self, published: str, pub_code: str, asset_class: str, region: str, slug: str) -> str:
        yyyy, mm = published[:4], published[5:7]
        slug = "-".join(re.sub(r"[^a-z0-9 ]", " ", slug.lower().replace("-", " ")).split()[:6])
        return f"{yyyy}-{mm}_{pub_code.upper()}_{self.asset_codes[asset_class]}_{self.region_codes[region]}_{slug}"


def load(root: Path = ROOT) -> Taxonomy:
    with open(root / "taxonomy" / "taxonomy.yaml") as fh:
        d = yaml.safe_load(fh)
    return Taxonomy(fields=d["fields"], naming=d["naming_convention"], asset_codes=d["asset_codes"],
                    region_codes=d["region_codes"])


STEM_RE = re.compile(r"^\d{4}-\d{2}_[A-Z]{2,6}_[A-Z]{2,5}_[A-Z]{2,4}_[a-z0-9]+(-[a-z0-9]+){0,5}$")


def stem_is_valid(stem: str) -> bool:
    return bool(STEM_RE.match(stem))
