import os
import zipfile
import pandas as pd
import json
from datetime import datetime

# ==========================
# CONFIGURATION
# ==========================

zip_path = r"C:\project rough\data\ADV_Filing_Data_20260101_20260131.zip"
extract_path = r"C:\project rough\extracted"
OUTPUT_DIR = r"C:\project rough\outputs"

os.makedirs(extract_path, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==========================
# STEP 1: Extract ZIP
# ==========================

with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    zip_ref.extractall(extract_path)

print("ZIP extracted successfully.")

# ==========================
# STEP 2: Collect FilingIDs
# ==========================

filing_ids = set()

for root, _, files in os.walk(extract_path):
    for file in files:
        if file.endswith(".csv"):
            df = pd.read_csv(
                os.path.join(root, file),
                dtype=str,
                on_bad_lines="skip",
                low_memory=False
            )
            if "FilingID" in df.columns:
                filing_ids.update(df["FilingID"].dropna().unique())

# Take small sample for now
sample_filing_ids = list(filing_ids)[:5]
print(f"Processing {len(sample_filing_ids)} FilingIDs")

# ==========================
# STEP 3: Process Each FilingID
# ==========================

for TARGET_FILING_ID in sample_filing_ids:

    structured_output = {
        "metadata": {
            "source": "IAPD Monthly ZIP",
            "coverage_period": "2026-01",
            "form_type": "Form ADV Part 1A",
            "extracted_at": datetime.utcnow().isoformat()
        },
        "filing_id": TARGET_FILING_ID,
        "crd_id": None,
        "tables": {}
    }

    for root, _, files in os.walk(extract_path):
        for file in files:
            if not file.endswith(".csv"):
                continue

            file_path = os.path.join(root, file)

            try:
                df = pd.read_csv(
                    file_path,
                    dtype=str,
                    low_memory=False,
                    on_bad_lines="skip"
                )

                df.columns = df.columns.str.strip()

                if "FilingID" not in df.columns:
                    continue

                df["FilingID"] = df["FilingID"].astype(str).str.strip()
                filtered = df[df["FilingID"] == str(TARGET_FILING_ID)]

                if filtered.empty:
                    continue

                table_name = file.replace(".csv", "")
                filtered = filtered.where(pd.notnull(filtered), None)

                structured_output["tables"][table_name] = filtered.to_dict(
                    orient="records"
                )

                if structured_output["crd_id"] is None:
                    for col in ["CRDNumber", "CRD", "CRD Number"]:
                        if col in filtered.columns:
                            structured_output["crd_id"] = filtered.iloc[0][col]
                            break

            except Exception as e:
                print(f"Error reading {file}: {e}")

    output_file = os.path.join(
        OUTPUT_DIR,
        f"filing_{TARGET_FILING_ID}.json"
    )

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(structured_output, f, indent=2)

    print(f"Created JSON for FilingID {TARGET_FILING_ID}")
