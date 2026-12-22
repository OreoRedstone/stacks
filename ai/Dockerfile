FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214 AS node

FROM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c

ARG TARGETARCH
ARG ORCA_VERSION=1.4.258
ARG ORCA_SHA256_AMD64=07645edac39da6b5b540725179ee800519db872c5cbee2037e6fba35819d7cea
ARG ORCA_SHA256_ARM64=049171ab5302b90e3f714bc75b2e9aa1934a0abc2903c0c9c1660026ee51515f

ARG CODEX_VERSION=latest
ARG OPENCODE_VERSION=latest

# Install system dependencies
RUN apt-get update \
    && apt-get install --no-install-recommends --yes \
        bash \
        ca-certificates \
        curl \
        git \
        openssh-client \
    && rm -rf /var/lib/apt/lists/*

# Install Node.js and npm
COPY --from=node /usr/local/ /usr/local/

# Install Codex and OpenCode
RUN npm install --global \
        "@openai/codex@${CODEX_VERSION}" \
        "opencode-ai@${OPENCODE_VERSION}" \
    && npm cache clean --force \
    && codex --version \
    && opencode --version

# Download and verify Orca Server
RUN set -eu; \
    case "${TARGETARCH}" in \
        amd64) orca_arch=x64; orca_sha256="${ORCA_SHA256_AMD64}" ;; \
        arm64) orca_arch=arm64; orca_sha256="${ORCA_SHA256_ARM64}" ;; \
        *) echo "Unsupported architecture: ${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    archive="orca-server-linux-${orca_arch}.tar.gz"; \
    curl --fail --show-error --silent --location \
        "https://github.com/stablyai/orca/releases/download/v${ORCA_VERSION}/${archive}" \
        --output "/tmp/${archive}"; \
    printf '%s  %s\n' "${orca_sha256}" "/tmp/${archive}" | sha256sum --check --status -; \
    mkdir -p /opt/orca-server; \
    tar -xzf "/tmp/${archive}" --directory /opt/orca-server --strip-components=1; \
    rm "/tmp/${archive}"; \
    chmod -R a+rX /opt/orca-server

# Create non-root user and configuration directories
RUN groupadd --gid 1000 orca \
    && useradd \
        --uid 1000 \
        --gid 1000 \
        --create-home \
        --home-dir /home/orca \
        --shell /bin/bash \
        orca \
    && mkdir -p \
        /projects \
        /home/orca/.local/bin \
        /home/orca/.codex \
        /home/orca/.config/opencode \
        /home/orca/.local/share/opencode \
        /home/orca/.local/state/opencode \
    && chown -R 1000:1000 /home/orca /projects

ENV HOME=/home/orca
ENV PATH=/home/orca/.local/bin:/usr/local/bin:/usr/bin:/bin

USER 1000:1000
WORKDIR /projects

EXPOSE 6768/tcp

CMD ["/opt/orca-server/bin/orca-ide", "serve", "--bind", "0.0.0.0", "--port", "6768", "--pairing-address", "applications.hs.74services.net", "--no-pairing"]
