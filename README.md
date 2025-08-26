# AWS Credit Risk Pipeline (Free Tier)

End-to-end, serverless pipeline using S3 → Lambda → Glue → Athena with SAM + GitHub Actions.

## Quick Start
1) Create three S3 buckets (unique names):
   - `crp-raw-<acct>-<region>`
   - `crp-curated-<acct>-<region>`
   - `crp-artifacts-<acct>-<region>`
2) In GitHub repo Settings → Secrets and variables → Actions, add:
   - `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`
3) Push this repo to GitHub. The workflow will build & deploy.

### Deploy locally (optional)
```bash
sam build
sam deploy --guided
```

## Ingest
Upload CSVs to `s3://crp-raw-*/ingest/date=YYYY-MM-DD/`.
Lambda ETL will write Parquet to `s3://crp-curated-*/creditrisk/part_date=YYYY-MM-DD/`.

## Athena
- Run `athena/ddl.sql` to create DB/Tables (or use a Glue Crawler on curated path).
- Use `athena/queries.sql` for examples.

## Diagram
See `diagrams/architecture.mmd` (Mermaid). Render in GitHub or VS Code extension.
