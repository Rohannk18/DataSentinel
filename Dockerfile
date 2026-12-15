FROM python:3.13-slim
WORKDIR /opt/datasentinel
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DS_STORE=/store
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt waitress==3.0.2 && mkdir -p /store/inbox && chown -R 10001:10001 /store
COPY app.py extensions.py index.html production.py ./
USER 10001:10001
EXPOSE 7843
CMD ["python","production.py"]
