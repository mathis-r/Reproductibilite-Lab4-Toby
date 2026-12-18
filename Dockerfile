FROM python:3.12-slim

WORKDIR /workspace
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir python-chess numpy matplotlib huggingface_hub safetensors

COPY maia3 /workspace/maia3
RUN pip install --no-cache-dir --no-deps -e /workspace/maia3

COPY scripts /workspace/scripts
COPY filter_lichess_pgn.py /workspace/

# Mount Toby-linux-full-2.0-2026-11-22/Toby and data/ at runtime:
# docker run --rm -v $(pwd)/Toby-linux-full-2.0-2026-11-22:/workspace/Toby-linux-full-2.0-2026-11-22 -v $(pwd)/data:/workspace/data -v $(pwd)/results:/workspace/results reproducible-project
CMD ["bash", "scripts/run_repro.sh"]
