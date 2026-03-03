FROM node:20-alpine AS base
# 使用淘宝 npm 镜像加速
RUN npm config set registry https://registry.npmmirror.com && \
    npm install -g pnpm@8.15.0 && \
    pnpm config set registry https://registry.npmmirror.com

FROM base AS builder
WORKDIR /app

# Copy workspace config
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml* ./
COPY packages/shared/package.json packages/shared/
COPY packages/web/package.json packages/web/

# Install deps
RUN pnpm install --frozen-lockfile || pnpm install

# Copy source
COPY packages/shared packages/shared
COPY packages/web packages/web

# Build
ENV NEXT_PUBLIC_API_URL=""
ENV BACKEND_URL=http://backend:8000
WORKDIR /app/packages/web
RUN pnpm build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production

COPY --from=builder /app/packages/web/.next/standalone ./
COPY --from=builder /app/packages/web/.next/static ./packages/web/.next/static
COPY --from=builder /app/packages/web/public ./packages/web/public

EXPOSE 3000
CMD ["node", "packages/web/server.js"]
