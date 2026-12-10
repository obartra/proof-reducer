FROM debian:bookworm-slim@sha256:88200866dfff7ea7f5cbcb6ec7c8a701889efe6fe859fe64d6990e4b07ea4171
ARG TARGETARCH
ARG LEAN_VERSION=4.35.0
RUN rm /etc/apt/sources.list.d/debian.sources \
 && printf '%s\n' 'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/20260901T000000Z/ bookworm main' >/etc/apt/sources.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends bubblewrap ca-certificates curl git python3 zstd \
 && rm -rf /var/lib/apt/lists/*
RUN set -eu; \
    case "$TARGETARCH" in \
      arm64) suffix=linux_aarch64; sha=c8f0f8a3920e839718b1343e6781fd80a3e9b1024fbcd7078eb30f54e806b028 ;; \
      amd64) suffix=linux; sha=7289597a44543246c9227b8cae501767e095ce17f6d448b95fc4a8dc97268f6d ;; \
      *) echo "Unsupported image architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    archive="lean-$LEAN_VERSION-$suffix.tar.zst"; \
    curl -fsSL "https://github.com/leanprover/lean4/releases/download/v$LEAN_VERSION/$archive" -o "/tmp/$archive"; \
    printf '%s  %s\n' "$sha" "/tmp/$archive" | sha256sum -c -; \
    mkdir /opt/lean; \
    tar --zstd -xf "/tmp/$archive" --strip-components=1 -C /opt/lean; \
    rm "/tmp/$archive"; \
    /opt/lean/bin/lean --version; \
    /opt/lean/bin/lake help comparator; \
    test -x /opt/lean/bin/leanexport; \
    dpkg-query -W bubblewrap
ENV PATH="/opt/lean/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 STAGE1_FIXTURE_TIER=full
WORKDIR /src
CMD ["python3", "-m", "unittest", "-v", "stage1.fixture"]
