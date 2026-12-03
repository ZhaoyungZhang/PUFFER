# PUFFER Docker Quickstart

Run a self-contained Stage I + Stage II (L1/L2/L3) quickstart against a containerized MySQL instance (defaulting to `mysql:9.7.1`, matching the paper) using a lightweight multi-stage runtime image with a single command:

```bash
cd docker
docker compose -f docker-compose.quickstart.yml up --build --abort-on-container-exit
```

Outputs from Stage I (`evaluation/docker_quickstart/stage1/`) and Stage II (`evaluation/docker_quickstart/stage2/`) are written directly into the mounted `../evaluation/` directory on your host.

## Optional Overrides

- Use a specific MySQL image tag (e.g., `mysql:8.4`; note MySQL `9.x` such as the default `mysql:9.7.1` is required for live Stage I → Stage II L1 plan-delta parsing via MySQL JSON `EXPLAIN` schema `2.0`, whereas `mysql:8.4` emits schema `1.0`):
  ```bash
  PUFFER_MYSQL_IMAGE=mysql:8.4 docker compose -f docker-compose.quickstart.yml up --build --abort-on-container-exit
  ```
- Require an explicit MySQL version prefix during quickstart (e.g., `9.7.1`):
  ```bash
  MYSQL_EXPECTED_VERSION_PREFIX=9.7.1 docker compose -f docker-compose.quickstart.yml up --build --abort-on-container-exit
  ```
- Adjust Stage I campaign duration or worker threads:
  ```bash
  DURATION_SECONDS=60 MAX_CAMPAIGN_DURATION_SECONDS=60 WORKERS=4 \
    docker compose -f docker-compose.quickstart.yml up --build --abort-on-container-exit
  ```
- Build behind an HTTP/HTTPS proxy (`Dockerfile` passes optional `http_proxy`/`https_proxy` build args to Maven/Gradle without baking proxy settings into the final runtime image):
  ```bash
  docker compose -f docker-compose.quickstart.yml build \
    --build-arg http_proxy=http://127.0.0.1:7890 \
    --build-arg https_proxy=http://127.0.0.1:7890
  ```
- Clean up containers and MySQL volume afterward:
  ```bash
  docker compose -f docker-compose.quickstart.yml down -v
  ```
