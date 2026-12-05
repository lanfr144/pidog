# PiDog Recycling Helper - PC image (the PiDog has no Docker and does not use this file).
# Only the PC dependencies are installed: no robot_hat, vilib, picamera2.
FROM python:3.12-slim

# System libraries: OpenCV runtime, V4L2 tools for the webcam check, curl-less network check is done in Python.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 v4l-utils \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt requirements-pc.txt ./
RUN pip install --no-cache-dir -r requirements-pc.txt

COPY . .

# Settings come from .env (env_file in docker-compose.yml), never baked into the image.
EXPOSE 8101
CMD ["python", "app.py"]
