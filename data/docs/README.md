---
title: Raw Public SRMIST Documents (`data/raw_docs/`)
url: 
topic: General
updated: 2026-12-11
---
# Raw Public SRMIST Documents (`data/raw_docs/`)

Place manually downloaded public PDFs or HTML pages from `https://www.srmist.edu.in` here (matching the filenames in `../docs_manifest.csv`), then run:

```bash python -m src.add_docs data/raw_docs ```

**Rules:** - Only public documents (no login-gated ERP/Student Portal files). - Do not include any personal student data.
