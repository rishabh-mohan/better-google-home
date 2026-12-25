FROM python:3.12-slim
RUN pip install --no-cache-dir aiortc aiohttp ytmusicapi
COPY server.py music.py photos.py hearing.py daily.py /
CMD ["python", "-u", "/server.py"]
