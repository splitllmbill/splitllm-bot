FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY bot.py api_client.py webhook.py ./
RUN useradd --create-home --uid 1000 appuser
USER appuser
EXPOSE 8080
CMD ["uvicorn", "webhook:app", "--host", "0.0.0.0", "--port", "8080"]
