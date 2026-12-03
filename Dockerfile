# The fig board as a container (used by Railway; works anywhere).
# Keep the database on a volume: mount one at /data.
FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[board]"

ENV FIG_DB=/data/fig.db
CMD ["fig", "board", "serve", "--host", "0.0.0.0"]
