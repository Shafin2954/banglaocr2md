FROM apify/actor-python:3.12

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-ben \
    && rm -rf /var/lib/apt/lists/*
USER myuser

COPY --chown=myuser:myuser pyproject.toml README.md LICENSE ./
COPY --chown=myuser:myuser src ./src
RUN pip install --no-cache-dir ".[actor]"

CMD ["python3", "-m", "banglaocr2md.actor"]
