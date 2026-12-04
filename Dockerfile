# The fig board as a container (used by Railway; works anywhere).
# Keep the database on a volume: mount one at /data.

# The console is a React application (D-12); its build is served by the board.
FROM node:22-slim AS console
WORKDIR /app/console
COPY console/package.json console/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY console ./
RUN npx vite build --outDir /app/console-build --emptyOutDir

FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY --from=console /app/console-build ./src/fig/board/console
RUN pip install --no-cache-dir ".[board]"

ENV FIG_DB=/data/fig.db
CMD ["fig", "board", "serve", "--host", "0.0.0.0"]
