FROM golang:1.25.7-bookworm AS go-tools
ARG NUCLEI_VERSION=v3.10.0
ARG HTTPX_VERSION=v1.8.0
RUN CGO_ENABLED=0 go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@${NUCLEI_VERSION} \
    && CGO_ENABLED=0 go install github.com/projectdiscovery/httpx/cmd/httpx@${HTTPX_VERSION}

FROM aquasec/trivy:0.77.0 AS trivy
FROM zricethezav/gitleaks:v8.30.1 AS gitleaks
FROM ghcr.io/zaproxy/zaproxy:2.17.1

USER root
ARG TESTSSL_VERSION=v3.2.2
ARG NUCLEI_TEMPLATES_VERSION=v10.5.4
ARG NIKTO_VERSION=2.6.1
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-pip python3-venv git dirb nmap openssl build-essential libpq-dev perl libjson-perl libnet-ssleay-perl libxml-writer-perl bsdextrautils \
    && git clone --depth 1 --branch "${TESTSSL_VERSION}" https://github.com/testssl/testssl.sh.git /opt/testssl \
    && git clone --depth 1 --branch "${NUCLEI_TEMPLATES_VERSION}" https://github.com/projectdiscovery/nuclei-templates.git /opt/nuclei-templates \
    && git clone --depth 1 --branch "${NIKTO_VERSION}" https://github.com/sullo/nikto.git /opt/nikto \
    && ln -s /opt/testssl/testssl.sh /usr/local/bin/testssl.sh \
    && ln -s /opt/nikto/program/nikto.pl /usr/local/bin/nikto \
    && rm -rf /var/lib/apt/lists/* /opt/testssl/.git /opt/nuclei-templates/.git /opt/nikto/.git

COPY --from=go-tools /go/bin/nuclei /usr/local/bin/nuclei
COPY --from=go-tools /go/bin/httpx /usr/local/bin/httpx
COPY --from=trivy /usr/local/bin/trivy /usr/local/bin/trivy
COPY --from=gitleaks /usr/bin/gitleaks /usr/local/bin/gitleaks

COPY scanner/pyproject.toml /tmp/secscan/pyproject.toml
COPY scanner/secscan /tmp/secscan/secscan
COPY backend/requirements.txt /tmp/backend-requirements.txt
RUN python3 -m venv /opt/semgrep-venv \
    && /opt/semgrep-venv/bin/pip install --no-cache-dir semgrep==1.189.0 \
    && ln -s /opt/semgrep-venv/bin/semgrep /usr/local/bin/semgrep \
    && python3 -m pip install --break-system-packages --no-cache-dir /tmp/secscan \
    && python3 -m pip install --break-system-packages --no-cache-dir -r /tmp/backend-requirements.txt

WORKDIR /app
COPY backend /app
COPY scanner/worker-entrypoint.sh /usr/local/bin/secscan-worker-entrypoint
RUN ln -s /zap/zap.sh /usr/local/bin/zap.sh \
    && mkdir -p /app/data/scan-results /work \
    && chown -R zap:zap /app/data /work \
    && chmod 0755 /usr/local/bin/secscan-worker-entrypoint
ENV DJANGO_SETTINGS_MODULE=matrix.settings PYTHONUNBUFFERED=1
ENTRYPOINT ["secscan-worker-entrypoint"]
CMD ["python3", "manage.py", "scan_worker"]
