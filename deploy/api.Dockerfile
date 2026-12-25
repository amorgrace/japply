FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY japply japply
COPY data data
COPY scripts scripts

# The database lives in /data, which is kept when the app is updated.
RUN useradd --create-home japply && mkdir /data output && chown japply /data output
USER japply
ENV DATABASE_URL=sqlite:////data/japply.db OUTPUT_DIR=/data/output

# One worker only: the daily check and the sign-up limits live inside the process.
# Only Caddy can reach the port, so its word on who the visitor is can be trusted.
CMD ["uvicorn", "japply.main:app", "--host", "0.0.0.0", "--forwarded-allow-ips", "*"]
