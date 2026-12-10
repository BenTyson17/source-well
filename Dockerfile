FROM python:3.12-slim
WORKDIR /app
COPY requirements-lock.txt .
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY app ./app
ENV PORT=8000
ENV CHROMA_PATH=/app/data/chroma
EXPOSE 8000
VOLUME ["/app/data/chroma"]
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]

