# The static site: built with Node, served by a small Caddy that only Caddy-in-front reaches.
FROM node:24-alpine AS build
WORKDIR /site
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY astro.config.mjs tsconfig.json ./
COPY public ./public
COPY src ./src
RUN npm run build

FROM caddy:2.10-alpine
COPY infra/Caddyfile.web /etc/caddy/Caddyfile
COPY --from=build /site/dist /srv
