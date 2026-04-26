FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY platform/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY platform/governance_suite ./governance_suite
COPY platform/run_pipeline.py ./run_pipeline.py
COPY platform/run_governance_only.py ./run_governance_only.py
COPY dbt ./dbt
COPY catalog ./catalog

CMD ["python", "run_pipeline.py"]
