FROM node:22-slim AS frontend-builder
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements-lock.txt .
RUN pip install --no-cache-dir -r requirements-lock.txt
COPY app ./app
COPY --from=frontend-builder /frontend/dist ./frontend/dist
ENV PORT=8000
ENV CHROMA_PATH=/app/data/chroma
EXPOSE 8000
VOLUME ["/app/data/chroma"]
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
