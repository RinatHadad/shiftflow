FROM node:24-alpine AS build
WORKDIR /ui
COPY package*.json ./
RUN npm ci --maxsockets=3 --no-fund --no-audit
COPY . .
ARG VITE_API_BASE_URL
RUN npm run build
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /ui/dist /usr/share/nginx/html
