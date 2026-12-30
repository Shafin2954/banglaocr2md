FROM apify/actor-python:3.12

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-ben \
    && rm -rf /var/lib/apt/lists/*
USER myuser

# Tesseract is built with OpenMP and starts one thread per host core. Under
# Apify's CPU quota (1 core per 4 GB) those threads fight each other and a
# page can take minutes, so OCR runs on a single thread.
ENV OMP_THREAD_LIMIT=1

COPY --chown=myuser:myuser pyproject.toml README.md LICENSE ./
COPY --chown=myuser:myuser src ./src
RUN pip install --no-cache-dir ".[actor]"

CMD ["python3", "-m", "banglaocr2md.actor"]
