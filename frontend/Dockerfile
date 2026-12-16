FROM node:22-slim

WORKDIR /app

COPY package.json package-lock.json ./
# The npm cache is kept between builds, so a retry continues where it stopped.
RUN --mount=type=cache,target=/root/.npm \
    npm ci --fetch-retries=10 --fetch-timeout=600000 --maxsockets=4

COPY . .

# NEXT_PUBLIC_* values are baked into the bundle at build time.
ARG NEXT_PUBLIC_API_URL=/api
ARG NEXT_PUBLIC_DEMO_MODE=1
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL \
    NEXT_PUBLIC_DEMO_MODE=$NEXT_PUBLIC_DEMO_MODE \
    NEXT_TELEMETRY_DISABLED=1

RUN npm run build

ENV NODE_ENV=production \
    HOSTNAME=0.0.0.0 \
    PORT=3000

EXPOSE 3000
CMD ["npm", "start"]
