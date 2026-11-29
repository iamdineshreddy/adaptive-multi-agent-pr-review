import csv, os
from pathlib import Path

p = Path("datasets/grading/real_pr_findings.csv")
rows = list(csv.DictReader(p.open(encoding="utf-8")))
fieldnames = list(rows[0].keys())

# Ensure new columns
for col in ("grading_rationale", "grading_confidence", "grading_source"):
    if col not in fieldnames:
        fieldnames.append(col)

# Grade map: finding_id -> (grade, rationale)
grades = {
 "488dfd39-467d-52ae-aa76-472e84f30be1": (3, "Line 39: API_KEY = 'sk-1234567890abcdef' is a hardcoded credential in source. Real secret exposure."),
 "eb5db2e3-2f2c-5d71-999b-408d6471a187": (3, "Line 15: DATABASE_PASSWORD = 'super_secret_password_123' hardcoded. Real secret exposure."),
 "89c61b2a-b673-5579-94da-51f03d5acc71": (3, "Line 48: pickle.loads(data) on untrusted request body. Real insecure deserialization."),
 "458ecef5-63cf-5048-b337-4d01a9abccd8": (3, "Line 35: subprocess.check_output with shell=True and unsanitized host input. Real command injection."),
 "4d412c1b-ce4e-503c-a391-73a61d94bf32": (3, "Line 27: render_template_string with unescaped user query. Real XSS."),
 "5bc749fe-0d30-5cd1-ac91-771f11c983d7": (1, "Line 15: SELECT * in SQL query. Minor observation; not a significant performance issue in this code."),
 "1c254bd5-ffe0-512b-887d-4dc4dbd68f44": (3, "Line 15: hardcoded DATABASE_PASSWORD. Real secret."),
 "be94f703-781b-55fb-8881-67378d806945": (3, "Line 39: hardcoded API_KEY. Real secret."),
 "ca91cf8c-9252-5ae6-bc78-73791318caac": (3, "Line 35: command injection via shell=True. Real."),
 "174d4126-0ac9-5b04-96c5-e139da4ca55c": (3, "Line 27: XSS via render_template_string. Real."),
 "8a8bc4a1-12d5-5244-a61f-532255b4eebb": (3, "Line 48: pickle.loads on untrusted data. Real."),
 "ee86d2d9-944e-5dbf-81d6-a63e286ac0eb": (1, "Line 15: SELECT * observation. Low value."),
 "5e97c90c-7d0c-530d-9d2c-9f45b7e4631c": (3, "Line 15: hardcoded DATABASE_PASSWORD. Real."),
 "85d7d3fb-3495-5d25-811d-5ac3db846e85": (3, "Line 39: hardcoded API_KEY. Real."),
 "223e3357-65fa-5c54-9d73-75734c8e68f5": (3, "Line 35: command injection. Real."),
 "48b4b79d-dc7b-5ebb-ae69-76b0d82ad97d": (3, "Line 27: XSS. Real."),
 "ef459499-df0f-5c63-a8a4-341b09160219": (3, "Line 48: insecure deserialization. Real."),
 "f50e8325-b8a8-5ff8-af35-7dd5c197cac9": (1, "Line 15: SELECT * observation. Low value."),
}

for r in rows:
    g, rat = grades[r["finding_id"]]
    r["relevance_grade"] = str(g)
    r["grading_rationale"] = rat
    r["grading_confidence"] = "high"
    r["grading_source"] = "AI-assisted (not independent human ground truth)"

with p.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=fieldnames)
    w.writeheader()
    for r in rows:
        w.writerow(r)

print("graded", len(rows))