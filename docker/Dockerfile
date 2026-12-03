# Stage 1: Build SQLancer JAR + dependencies and WeTune static worker from source
FROM maven:3.9.13-eclipse-temurin-17 AS builder

WORKDIR /build

COPY pom.xml /build/pom.xml
COPY .settings /build/.settings
COPY src /build/src
COPY test /build/test
COPY third_party /build/third_party
COPY tools /build/tools

# Honor optional http_proxy/https_proxy build args for Java (Maven & Gradle) without leaking proxy config into the image
RUN set -eu; \
    PROXY_URL="${https_proxy:-${HTTPS_PROXY:-${http_proxy:-${HTTP_PROXY:-}}}}"; \
    MVN_PROXY_ARGS=""; \
    GRADLE_PROXY_ARGS=""; \
    if [ -n "$PROXY_URL" ]; then \
      HP="${PROXY_URL#*://}"; \
      HP="${HP##*@}"; \
      HP="${HP%%/*}"; \
      case "$HP" in \
        *:*) \
          PROXY_HOST="${HP%:*}"; \
          PROXY_PORT="${HP##*:}"; \
          if [ -n "$PROXY_HOST" ] && [ -n "$PROXY_PORT" ]; then \
            printf '<settings><proxies><proxy><id>http-proxy</id><active>true</active><protocol>http</protocol><host>%s</host><port>%s</port></proxy><proxy><id>https-proxy</id><active>true</active><protocol>https</protocol><host>%s</host><port>%s</port></proxy></proxies></settings>\n' \
              "$PROXY_HOST" "$PROXY_PORT" "$PROXY_HOST" "$PROXY_PORT" > /tmp/m2-proxy-settings.xml; \
            MVN_PROXY_ARGS="-s /tmp/m2-proxy-settings.xml -Dhttp.proxyHost=${PROXY_HOST} -Dhttp.proxyPort=${PROXY_PORT} -Dhttps.proxyHost=${PROXY_HOST} -Dhttps.proxyPort=${PROXY_PORT}"; \
            GRADLE_PROXY_ARGS="-Dhttp.proxyHost=${PROXY_HOST} -Dhttp.proxyPort=${PROXY_PORT} -Dhttps.proxyHost=${PROXY_HOST} -Dhttps.proxyPort=${PROXY_PORT}"; \
            export GRADLE_OPTS="${GRADLE_OPTS:-} ${GRADLE_PROXY_ARGS}"; \
          fi; \
          ;; \
      esac; \
    fi; \
    chmod +x /build/tools/wetune-static-worker/gradlew; \
    mvn -B $MVN_PROXY_ARGS -DskipTests package; \
    (cd /build/tools/wetune-static-worker && ./gradlew --no-daemon $GRADLE_PROXY_ARGS installDist); \
    rm -f /tmp/m2-proxy-settings.xml

# Stage 2: Lightweight runtime image (JRE 17 + Python Stage II + MySQL client only)
FROM eclipse-temurin:17-jre-jammy AS runtime

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      bash \
      ca-certificates \
      gawk \
      mysql-client \
      procps \
      python3 \
      python3-pip \
      util-linux && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /workspace/PUFFER

COPY scripts/pdg_validation/requirements.txt scripts/pdg_validation/requirements.txt
RUN python3 -m pip install --no-cache-dir --upgrade pip && \
    python3 -m pip install --no-cache-dir -r scripts/pdg_validation/requirements.txt

COPY --from=builder /build/target/sqlancer-2.0.0.jar /workspace/PUFFER/target/sqlancer-2.0.0.jar
COPY --from=builder /build/target/lib /workspace/PUFFER/target/lib
COPY --from=builder /build/tools/wetune-static-worker/build/install/wetune-static-worker /workspace/PUFFER/tools/wetune-static-worker/build/install/wetune-static-worker

COPY third_party/wetune/wtune_data/prepared/rules.txt /workspace/PUFFER/third_party/wetune/wtune_data/prepared/rules.txt
COPY configs /workspace/PUFFER/configs
COPY scripts /workspace/PUFFER/scripts
COPY puffer_case_investigator /workspace/PUFFER/puffer_case_investigator
COPY examples /workspace/PUFFER/examples
COPY experiments_data /workspace/PUFFER/experiments_data
COPY docker/quickstart.sh /workspace/PUFFER/docker/quickstart.sh

RUN chmod +x /workspace/PUFFER/docker/quickstart.sh /workspace/PUFFER/scripts/*.sh \
      /workspace/PUFFER/tools/wetune-static-worker/build/install/wetune-static-worker/bin/wetune-static-worker

ENTRYPOINT ["/workspace/PUFFER/docker/quickstart.sh"]
