# The First Republic: one small container with the simulation and its game. No GPU, no scientific packages, no Node.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONUTF8=1 SAVE_DIR=/var/data PORT=8080
WORKDIR /app
RUN pip install --no-cache-dir "gunicorn==23.0.0"
COPY pyproject.toml ./
COPY data ./data
COPY vits ./vits
COPY product ./product
COPY deployment/start.sh ./start.sh
RUN chmod 0555 start.sh && mkdir -p /var/data
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health', timeout=4)"
CMD ["./start.sh"]
