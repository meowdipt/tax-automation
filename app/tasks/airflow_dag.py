from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from app.tasks.tasks import generate_period_reports

def run_reports(**context):
    params = context.get("params", {})
    start = params.get("start", "2025-01-01")
    end = params.get("end", "2025-01-31")
    result = generate_period_reports.delay(start, end)
    return result.id

with DAG(
    dag_id="tax_reporting",
    start_date=datetime(2025, 1, 1),
    schedule_interval="@monthly",
    catchup=False,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    }
) as dag:
    generate_task = PythonOperator(
        task_id="generate_reports",
        python_callable=run_reports,
        provide_context=True
    )