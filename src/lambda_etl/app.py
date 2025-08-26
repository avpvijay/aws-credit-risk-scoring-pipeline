import os, io, json, gzip, datetime as dt
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import boto3

s3 = boto3.client('s3')

RAW_BUCKET = os.environ.get('RAW_BUCKET')
CURATED_BUCKET = os.environ.get('CURATED_BUCKET')

def _read_csv_from_prefix(bucket, prefix):
    objs = boto3.resource('s3').Bucket(bucket).objects.filter(Prefix=prefix)
    frames = []
    for o in objs:
        if o.key.endswith('.csv'):
            body = boto3.resource('s3').Object(bucket, o.key).get()['Body'].read()
            df = pd.read_csv(io.BytesIO(body))
            frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

def _risk_score(row):
    # toy score in [0,1] using a simple logistic proxy
    dti = min(max(row.get('debt_to_income', 0), 0), 2)  # cap
    lates = row.get('late_payments', 0)
    hist = row.get('credit_history_years', 0)
    z = 1.2*dti + 0.4*lates - 0.1*hist
    # squashing
    return 1/(1+pow(2.71828, -z))

def lambda_handler(event, context):
    # Date partition
    today = dt.datetime.utcnow().date().isoformat()
    # If S3 event, derive date from key
    s3_event_date = None
    if 'Records' in event:
        for r in event['Records']:
            k = r.get('s3', {}).get('object', {}).get('key', '')
            # expect ingest/date=YYYY-MM-DD/
            for part in k.split('/'):
                if part.startswith('date='):
                    s3_event_date = part.split('=')[1]
                    break
    part_date = s3_event_date or today

    raw_prefix = f"ingest/date={part_date}/"
    applicants = _read_csv_from_prefix(RAW_BUCKET, raw_prefix + 'applicants')
    loans = _read_csv_from_prefix(RAW_BUCKET, raw_prefix + 'loans')

    if applicants.empty or loans.empty:
        print('No data found for', part_date)
        return {'status': 'no_data', 'part_date': part_date}

    # Basic cleaning/schema
    applicants.columns = [c.strip().lower() for c in applicants.columns]
    loans.columns = [c.strip().lower() for c in loans.columns]

    required_app_cols = {'applicant_id','age','income','credit_history_years'}
    required_loan_cols = {'applicant_id','loan_amount','late_payments','debt_to_income'}
    assert required_app_cols.issubset(set(applicants.columns)), 'Applicants schema mismatch'
    assert required_loan_cols.issubset(set(loans.columns)), 'Loans schema mismatch'

    # Dedupe & types
    applicants = applicants.drop_duplicates(subset=['applicant_id'])
    for c in ['age','income','credit_history_years']:
        applicants[c] = pd.to_numeric(applicants[c], errors='coerce')

    for c in ['loan_amount','late_payments','debt_to_income']:
        loans[c] = pd.to_numeric(loans[c], errors='coerce')

    # Join
    df = pd.merge(loans, applicants, on='applicant_id', how='inner')

    # Score
    df['risk_score'] = df.apply(_risk_score, axis=1)

    # Write Parquet partitioned by part_date
    table = pa.Table.from_pandas(df)
    out_prefix = f"creditrisk/part_date={part_date}/"
    key = out_prefix + 'risk_scores.parquet'
    buf = io.BytesIO()
    pq.write_table(table, buf, compression='snappy')
    s3.put_object(Bucket=CURATED_BUCKET, Key=key, Body=buf.getvalue())

    return {'status': 'ok', 'records': len(df), 'part_date': part_date, 'output': f's3://{CURATED_BUCKET}/{key}'}
