FROM node:24-bookworm-slim AS build

WORKDIR /usr/src/frontend

RUN npm install -g pnpm@11.25.0

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./

RUN pnpm install --frozen-lockfile

COPY . ./

RUN pnpm build

FROM nginx:alpine AS runtime
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /usr/src/frontend/dist/ /usr/share/nginx/html/
