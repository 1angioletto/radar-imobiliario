# Coleta diária do Radar (Cloud Run Job).
# Imagem oficial do Playwright: Chromium e dependências do sistema já instalados.
FROM mcr.microsoft.com/playwright/python:v1.60.0-noble

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    # Headless "novo" do Chromium (channel=chromium no runner): Chrome completo
    # sem janela. Testado na OLX; dispensa Xvfb (o xvfb-run travava no job).
    RADAR_HEADLESS=true \
    RADAR_OUTPUT_DIR=/tmp/radar/output \
    ENABLE_PUBSUB=false

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt

COPY radar_pipeline ./radar_pipeline

# A pasta debug/ (HTML + screenshot quando a listagem vem vazia) fica no disco
# efêmero do job; os logs do Cloud Run registram quando isso acontece.
CMD ["python", "-m", "radar_pipeline", "full"]
