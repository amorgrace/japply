FROM node:22-slim
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1

COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY web .
RUN npm run build && npm prune --omit=dev --no-audit --no-fund && chown -R node .next

USER node
CMD ["./node_modules/.bin/next", "start"]
