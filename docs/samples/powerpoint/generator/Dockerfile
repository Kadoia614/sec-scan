FROM node:20-bookworm

# Python + LibreOffice (QA render) + poppler (pdf->png) + fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-pip python3-venv \
      libreoffice-impress \
      poppler-utils \
      fonts-liberation fonts-dejavu-core fontconfig \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --break-system-packages \
      python-pptx Pillow lxml defusedxml

WORKDIR /work
RUN npm install pptxgenjs@3.12.0 >/dev/null 2>&1 || npm install pptxgenjs

ENV NODE_PATH=/work/node_modules
CMD ["bash"]
