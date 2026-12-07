FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py poc.py markdown_render.py ./
RUN useradd --create-home poc
USER poc
ENV PYTHONUNBUFFERED=1
CMD ["python", "app.py"]
