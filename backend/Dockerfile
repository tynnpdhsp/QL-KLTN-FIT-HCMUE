FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 STORAGE_DIR=/srv/data/files
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY database /srv/database
COPY backend/start.sh ./
COPY backend/app ./app
COPY backend/sample ./sample
RUN useradd --create-home kltn && mkdir /srv/data && chown kltn /srv/data
USER kltn
CMD ["sh", "start.sh"]
