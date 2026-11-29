FROM python:3.13-slim-trixie

# Tesseract does the OCR; libglib is needed by OpenCV.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr libglib2.0-0t64 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --uid 1000 --create-home bot \
 && mkdir -p data logs \
 && chown -R bot:bot /app
USER bot

ENV PYTHONUNBUFFERED=1 TZ=Asia/Singapore
# ADMINS is a comma-separated list of Telegram usernames, written to admins.txt.
CMD ["sh", "-c", "printf '%s\\n' \"${ADMINS:-}\" | tr ',' '\\n' > admins.txt && exec python main.py"]
