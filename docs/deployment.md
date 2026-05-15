# Deployment

Development:

```bash
docker compose -f docker-compose.dev.yml up --build
```

Production:

```bash
docker compose up --build -d
```

GPU-enabled Compose:

```bash
docker compose -f docker-compose.gpu.yml up --build
```

