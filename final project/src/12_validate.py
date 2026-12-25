import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
docs = pd.read_csv(ROOT / "data/documents.csv")
roles = pd.read_csv(ROOT / "data/women_roles.csv")
unc = pd.read_csv(ROOT / "data/candidates_uncertain.csv")
texts = pd.read_csv(ROOT / "data/texts.csv")

lines = []
def p(*args):
    s = " ".join(str(a) for a in args)
    print(s)
    lines.append(s)

p("=== STRUCTURE ===")
p("docs", len(docs), "unique", docs["doc_id"].nunique())
p("texts", len(texts), "unique", texts["doc_id"].nunique())
p("roles", len(roles), "unique record_id", roles["record_id"].nunique())
p("uncertain", len(unc), "unique record_id", unc["record_id"].nunique())
p("documents with women", int((docs["has_woman"] == 1).sum()))
p("sum n_woman_records", int(docs["n_woman_records"].sum()))
p("sum n_uncertain_records", int(docs["n_uncertain_records"].sum()))
p("documents with author field female/mixed", int(docs["author_gender_bld"].isin(["женский", "мужской и женский"]).sum()))
p("female/mixed field docs lacking author record", int(((docs["author_gender_bld"].isin(["женский", "мужской и женский"])) & (docs["n_female_author_records"] == 0)).sum()))
p("role counts", roles["role"].value_counts().to_dict())
p("author events", int((roles["role"] == "author").sum()))
p("addressee events", int((roles["role"] == "addressee").sum()))
p("mention events", int((roles["role"] == "mentioned").sum()))
p("documents with female author record", int((docs["n_female_author_records"] > 0).sum()))
p("documents with women but no female author", int(((docs["has_woman"] == 1) & (docs["n_female_author_records"] == 0)).sum()))
p("documents with women but no female author, %", round(((docs["has_woman"] == 1) & (docs["n_female_author_records"] == 0)).sum() / (docs["has_woman"] == 1).sum() * 100, 1))
p("documents with only uncertain records", int(((docs["has_woman"] == 0) & (docs["n_uncertain_records"] > 0)).sum()))
p("documents with women and uncertain", int(((docs["has_woman"] == 1) & (docs["n_uncertain_records"] > 0)).sum()))
p("author gender distribution", docs["author_gender_bld"].fillna("").value_counts().to_dict())
p("material", docs["material"].value_counts().to_dict())
p("empty date_start", int(docs["date_start"].isna().sum()))
p("empty text", int(texts["text"].isna().sum() + (texts["text"].astype(str).str.len() == 0).sum()))
p("empty translation", int(texts["translation_ru"].isna().sum() + (texts["translation_ru"].astype(str).str.len() == 0).sum()))

p("\n=== CONSISTENCY ===")
p("has_woman != (n_woman_records>0)", int(((docs["has_woman"] == 1) != (docs["n_woman_records"] > 0)).sum()))
p("role missing doc_id", int(roles["doc_id"].isna().sum()))
p("role doc_id not in docs", int((~roles["doc_id"].isin(docs["doc_id"])).sum()))
p("role missing source_url", int(roles["source_url"].isna().sum()))
p("role missing evidence", int(roles["evidence"].isna().sum()))
p("role missing quote", int(roles["evidence_quote"].isna().sum()))
p("role missing person_ref", int(roles["person_ref"].isna().sum()))
p("role missing certainty", int(roles["certainty"].isna().sum()))
p("role missing source_level", int(roles["source_level"].isna().sum()))
p("role missing link_type", int(roles["link_type"].isna().sum()))
p("role missing role", int(roles["role"].isna().sum()))
p("duplicate exact (doc, role, person_ref)", int(roles.duplicated(["doc_id", "role", "person_ref"]).sum()))
p("duplicate (doc, role, person_name_norm, noname)", int(roles.dropna(subset=["person_name_norm"]).duplicated(["doc_id", "role", "person_name_norm"]).sum()))
p("record IDs duplicated", int(roles["record_id"].duplicated().sum()))
p("uncertain IDs duplicated", int(unc["record_id"].duplicated().sum()))

p("\n=== AUTHOR GENDER ===")
p("female author docs with BLD male", roles[(roles["role"] == "author") & (roles["bld_author_gender"] == "мужской")]["doc_id"].tolist())
p("female author docs with BLD empty", roles[(roles["role"] == "author") & (roles["bld_author_gender"].isna())]["doc_id"].tolist())
p("author field female/mixed docs without author record", docs[(docs["author_gender_bld"].isin(["женский", "мужской и женский"])) & (docs["n_female_author_records"] == 0)]["doc_id"].tolist())
p("documents with n_female_author_records > 1", docs[docs["n_female_author_records"] > 1][["doc_id", "n_female_author_records"]].to_dict("records"))

p("\n=== SOURCES ===")
p("role source_level", roles["source_level"].value_counts().to_dict())
p("role certainty", roles["certainty"].value_counts().to_dict())
p("role link_type", roles["link_type"].value_counts().to_dict())
p("named by role", roles.groupby("role")["named"].agg(["sum", "count"]).to_dict())
p("reasons", unc["reason"].value_counts().to_dict())
p("uncertain docs", sorted(unc["doc_id"].unique().tolist()))
p("uncertain roles", unc["role"].value_counts().to_dict())

p("\n=== FILES ===")
p("raw cards", sum(1 for _ in (ROOT / "data/raw/bld_cards.jsonl").open(encoding="utf-8")))
p("html files", len(list((ROOT / "data/raw/cards").glob("*.html"))))
p("docs csv bytes", (ROOT / "data/documents.csv").stat().st_size)
p("roles csv bytes", (ROOT / "data/women_roles.csv").stat().st_size)

(ROOT / "analysis").mkdir(exist_ok=True)
(ROOT / "analysis/validation_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
