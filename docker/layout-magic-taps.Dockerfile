# syntax=docker/dockerfile:1.7
# Worker-only diagnostic. Use the same SG13G2 emitter image for all variants.
ARG LAYOUT_BASE=circuit-bench-layout:sg13-emitter-test
FROM ubuntu:24.04@sha256:b7521181b30c566b297c6b60a0a59124213353c05552c67c76285ffef2866486 AS builder
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      build-essential ca-certificates tcl-dev tk-dev libcairo2-dev libx11-dev libxext-dev \
      zlib1g-dev m4 csh python3 && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:0cbec0726a2c119b8e092fcd95481d04769543e6b84528f499f44e693c5fc02f https://codeload.github.com/RTimothyEdwards/magic/tar.gz/2d29aa6a8c54efd5b146f0a47826a9c10341e43c /control.tgz
ADD --checksum=sha256:b9a23edf5ccfb2f1dc1f2253c2c1da02819afb080d8965abbe179b4aec3fa003 https://codeload.github.com/Arcadia-1/magic/tar.gz/20b9a90b50eda476b4d28ff9d3a1107cae5abb4f /candidate.tgz
ADD --checksum=sha256:aefa19253c1d076e1d1a836f7cbea1af7487f02e1c0501a4206b8fb827ed26fd https://codeload.github.com/Arcadia-1/magic/tar.gz/b8372fb5f9cfb941c73635a06f0645480720d16c /window.tgz
ADD --checksum=sha256:a7db9bdd6ea6df0e29f4f07c989511104095995173e81379dc29a0dfffd026fa https://codeload.github.com/Arcadia-1/magic/tar.gz/5c7e47fca2e9c87ef7e3621fbb80b8b5a4f0b08f /once.tgz
ADD --checksum=sha256:c04df3fabda5cdcf4e0552063a78116abe7cfa7273b14ed9976d03bf54aae3e0 https://codeload.github.com/Arcadia-1/magic/tar.gz/758e26b45f0f81c77a72ccf043a1688415b9e815 /base-window.tgz
WORKDIR /src
ARG VARIANT
RUN set -eu; case "$VARIANT" in control|candidate|window|once|base-window) ;; *) exit 2 ;; esac; \
    tar xzf "/$VARIANT.tgz" --strip-components=1; \
    grep -Fx '8.3.715' VERSION; \
    sha256sum "/$VARIANT.tgz" resis/ResMain.c resis/ResUtils.c resis/ResBasic.c resis/resis.h; \
    ./configure --prefix=/foss/tools/magic --without-opengl; \
    make prepare; make -j4; make install; \
    test -s /foss/tools/magic/lib/magic/tcl/tclmagic.so

FROM ${LAYOUT_BASE}
USER root
ENV CAD_ROOT=/foss/tools/magic/lib
RUN test -f "$CAD_ROOT/magic/tcl/tclmagic.so" && test -x "$CAD_ROOT/magic/tcl/magicdnull"
COPY --from=builder /foss/tools/magic/lib/magic/tcl/tclmagic.so /foss/tools/magic/lib/magic/tcl/tclmagic.so
RUN set -eu; cd "$CAD_ROOT/magic/tcl"; \
    test "$(readlink -f "$(command -v magic)")" = "$(readlink -f /foss/tools/magic/bin/magic)"; \
    ldd tclmagic.so > /tmp/taps-ldd; cat /tmp/taps-ldd; \
    ! grep -q 'not found' /tmp/taps-ldd || exit 1; rm /tmp/taps-ldd; \
    sha256sum magicdnull magic.tcl tclmagic.so; \
    magic --version | grep -F 8.3.715
ARG VARIANT
LABEL org.opencontainers.image.description="Experimental Magic cross-plane terminal lookup" \
      org.arcadia.magic.variant="${VARIANT}"
