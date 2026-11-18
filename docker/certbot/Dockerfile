FROM certbot/certbot:v5.6.0

COPY docker/certbot/bootstrap-certificates.sh /usr/local/bin/bootstrap-certificates.sh
COPY docker/certbot/reload-nginx.sh /usr/local/bin/reload-nginx.sh
COPY docker/certbot/healthcheck.sh /opt/healthcheck.sh
RUN chmod +x /usr/local/bin/bootstrap-certificates.sh /usr/local/bin/reload-nginx.sh /opt/healthcheck.sh