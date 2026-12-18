FROM python:3.12-slim
WORKDIR /app
COPY requirements/monitoring.txt .
RUN pip install --no-cache-dir -r monitoring.txt && pip check
COPY src/monitoring/drift.py src/monitoring/drift.py
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 10001
RUN python -m src.monitoring.drift
ENTRYPOINT ["python", "-m", "src.monitoring.drift"]
