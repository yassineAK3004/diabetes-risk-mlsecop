FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/cache
WORKDIR /srv
RUN apt-get -o APT::Update::Error-Mode=any update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/*
COPY requirements/api.txt requirements/api.txt
RUN python -m pip install --no-cache-dir -r requirements/api.txt \
    && python -m pip check \
    && mkdir /cache && chown 10001:10001 /cache
COPY api/ api/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=4s --start-period=120s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready',timeout=3)"]
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
