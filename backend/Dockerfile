# InclusiveTalk backend — Fastify + WebSocket, run with tsx (no build step).
#
#   docker build -t inclusivetalk-backend ./backend
#   docker run --rm -p 3001:3001 inclusivetalk-backend
#
# The platform (Render, Railway, Fly …) passes PORT; 3001 is the local default.

FROM node:22-alpine

ENV NODE_ENV=production \
    PORT=3001

WORKDIR /app

# Dependencies first, so they are cached between code changes.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev && npm cache clean --force

COPY tsconfig.json ./
COPY src ./src
COPY assets ./assets
RUN mkdir -p /app/data && chown node:node /app/data

# Run as the unprivileged user that ships with the image.
USER node

EXPOSE 3001

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- "http://127.0.0.1:${PORT}/" >/dev/null || exit 1

# Node is PID 1 directly (not npm), so it receives SIGTERM and shuts down cleanly.
CMD ["node", "--import", "tsx", "src/server.ts"]
