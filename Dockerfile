FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY frontend ./frontend
COPY fixtures ./fixtures
RUN mkdir -p /app/data
ENV FRAGRELAY_DB=/app/data/fragrelay.sqlite
EXPOSE 15011
CMD ["python", "-m", "uvicorn", "backend.fragrelay.app:app", "--host", "0.0.0.0", "--port", "15011"]