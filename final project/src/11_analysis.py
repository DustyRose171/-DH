import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis"
OUT.mkdir(exist_ok=True)

docs = pd.read_csv(ROOT / "data/documents.csv")
roles = pd.read_csv(ROOT / "data/women_roles.csv")
unc = pd.read_csv(ROOT / "data/candidates_uncertain.csv")

roles["named"] = pd.to_numeric(roles["named"], errors="coerce")
docs["has_woman"] = pd.to_numeric(docs["has_woman"], errors="coerce")

print("documents", len(docs))
print("roles", len(roles))
print("role counts", roles["role"].value_counts().to_dict())
print("source levels", roles["source_level"].value_counts().to_dict())
print("certainty", roles["certainty"].value_counts().to_dict())
print("named by role", roles.groupby("role")["named"].agg(["sum", "count"]).to_dict())
print("uncertain", len(unc), unc["reason"].value_counts().to_dict())

# Documents with women and author-only comparison.
has_woman = docs[docs["has_woman"] == 1]
has_author = has_woman[has_woman["n_female_author_records"] > 0]
no_author = has_woman[has_woman["n_female_author_records"] == 0]
print("\nhas_woman", len(has_woman))
print("has female author record", len(has_author))
print("has female addressee/mention but no female author", len(no_author))
print("share without female author", round(len(no_author) / len(has_woman) * 100, 1))
print("author field female/mixed", ((docs["author_gender_bld"].isin(["женский", "мужской и женский"])).sum()))
print("female/mixed field docs without female author record", ((docs["author_gender_bld"].isin(["женский", "мужской и женский"])) & (docs["n_female_author_records"] == 0)).sum())
print("female author records with male field", roles[(roles["role"] == "author") & (roles["bld_author_gender"] == "мужской")]["doc_id"].tolist())
print("author gender distribution", docs["author_gender_bld"].fillna("").value_counts().to_dict())

# Role by century.
roles["century"] = roles["doc_id"].map(docs.set_index("doc_id")["century"])
roles["city"] = roles["doc_id"].map(docs.set_index("doc_id")["city"])
roles["category"] = roles["doc_id"].map(docs.set_index("doc_id")["category"])
roles["genre"] = roles["doc_id"].map(docs.set_index("doc_id")["genre"])
print("\nrole by century")
print(pd.crosstab(roles["century"], roles["role"]))
print("\nrole by category")
print(pd.crosstab(roles["category"], roles["role"]))
print("\nrole by source")
print(pd.crosstab(roles["source_level"], roles["role"]))
print("\nrole by city")
print(pd.crosstab(roles["city"], roles["role"]))
print("\ntop names")
print(roles["person_name_norm"].dropna().value_counts().head(25))

# Write summary tables.
pd.crosstab(roles["century"], roles["role"]).to_csv(OUT / "roles_by_century.csv")
pd.crosstab(roles["category"], roles["role"]).to_csv(OUT / "roles_by_category.csv")
pd.crosstab(roles["source_level"], roles["role"]).to_csv(OUT / "roles_by_source.csv")
pd.crosstab(roles["city"], roles["role"]).to_csv(OUT / "roles_by_city.csv")
roles["person_name_norm"].dropna().value_counts().rename_axis("name").reset_index(name="count").to_csv(OUT / "top_names.csv", index=False)
no_author[["doc_id", "city", "century", "content", "n_female_addressee_records", "n_female_mention_records"]].to_csv(OUT / "documents_without_female_author.csv", index=False)
unc.to_csv(OUT / "uncertain_records.csv", index=False)

# Print examples for README.
print("\nExamples of documents with women but no female author:")
print(no_author[["doc_id", "century", "content"]].head(15).to_string(index=False))
print("\nExamples of named women in translation lists:")
print(roles[(roles["source_level"] == "translation") & (roles["named"] == 1)][["doc_id", "person_ref", "evidence_quote"]].head(10).to_string(index=False))
