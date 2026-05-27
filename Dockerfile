FROM python:3.10-slim

# Dependências do sistema: PostGIS + Pillow + PDF + pycairo (xhtml2pdf → reportlab)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gdal-bin \
    libgdal-dev \
    libgeos-dev \
    libproj-dev \
    gcc \
    libjpeg-dev \
    zlib1g-dev \
    gettext \
    libcairo2-dev \
    pkg-config \
    # Wagtail image processing (rendições automáticas)
    libvips42 \
    libvips-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONPATH=/app/src
ENV DJANGO_SETTINGS_MODULE=ieb_project.settings
