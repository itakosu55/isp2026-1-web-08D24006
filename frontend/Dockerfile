FROM ghcr.io/pnpm/pnpm:11

RUN pnpm runtime set node 24 -g

WORKDIR /app

COPY package.json pnpm-lock.yaml ./

RUN pnpm install --frozen-lockfile

RUN pnpm exec playwright install-deps
RUN pnpm exec playwright install
