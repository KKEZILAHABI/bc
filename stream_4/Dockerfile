# Stream 4 dashboard. Built by the `web` service in docker-compose.yml (profile "web").
# Contract 6: container port 5173, host port WEB_PORT (default 5180).

# ---- build the static site ----
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# ---- serve it, and forward /api to the api service ----
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 5173
