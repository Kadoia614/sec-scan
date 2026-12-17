FROM golang:1.24-bookworm AS go-tools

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
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates dirb git nikto nmap openssl \
    && git clone --depth 1 --branch "${TESTSSL_VERSION}" https://github.com/testssl/testssl.sh.git /opt/testssl \
    && git clone --depth 1 --branch "${NUCLEI_TEMPLATES_VERSION}" https://github.com/projectdiscovery/nuclei-templates.git /opt/nuclei-templates \
    && ln -s /opt/testssl/testssl.sh /usr/local/bin/testssl.sh \
    && rm -rf /var/lib/apt/lists/* /opt/testssl/.git /opt/nuclei-templates/.git

COPY --from=go-tools /go/bin/nuclei /usr/local/bin/nuclei
COPY --from=go-tools /go/bin/httpx /usr/local/bin/httpx
COPY --from=trivy /usr/local/bin/trivy /usr/local/bin/trivy
COPY --from=gitleaks /usr/bin/gitleaks /usr/local/bin/gitleaks
WORKDIR /opt/secscan
COPY pyproject.toml ./
COPY secscan ./secscan
RUN python3 -m pip install --break-system-packages --no-cache-dir . semgrep==1.189.0 \
    && mkdir -p /work/results \
    && useradd --create-home --uid 10001 scanner \
    && chown -R scanner:scanner /work

USER scanner
WORKDIR /work
ENTRYPOINT ["sec-scan"]
