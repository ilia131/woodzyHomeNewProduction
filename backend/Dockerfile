FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system khaneh \
    && useradd --system --gid khaneh --no-create-home khaneh \
    && install -d -o khaneh -g khaneh /srv/static /srv/media
COPY --chown=khaneh:khaneh . .
USER khaneh
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
