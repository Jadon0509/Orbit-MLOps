FROM node:22-slim AS web
WORKDIR /web
COPY dashboard.jsx .
RUN npm install --no-audit --no-fund react@18.3.1 react-dom@18.3.1 esbuild@0.25.12 && ./node_modules/.bin/esbuild dashboard.jsx --bundle --minify --outfile=public/bundle.js

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 LOCAL_MODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HOME=/home/demo FASTEMBED_CACHE_PATH=/home/demo/embeddings
COPY requirements.txt advanced.txt ./
RUN pip install --no-cache-dir -r advanced.txt && useradd -m -u 10001 demo && chown demo /app
COPY --from=web --chown=demo /web/public ./public
COPY --chown=demo app.py engine.py service.py  ./
USER demo
RUN python service.py
EXPOSE 8000
CMD ["uvicorn","service:api","--host","0.0.0.0","--port","8000"]
