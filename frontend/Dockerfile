FROM node:22-bookworm-slim AS build
WORKDIR /app
COPY . .
RUN npm ci && npm cache clean --force && npm run build && rm -rf node_modules .next/cache
FROM node:22-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production HOSTNAME=0.0.0.0
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
USER node
CMD ["node", "server.js"]
