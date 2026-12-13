# IIC-OSIC-TOOLS 2026.11, linux/amd64. No contest or scoring code.
FROM hpretl/iic-osic-tools@sha256:cc1057d0d7a507368d0faf65348db2a75780299efacdab92c1e2a8ec3b262ad3 AS stack
USER root
ADD --checksum=sha256:f7584fe2d0622d0d3fb8db3d5bc1f27a6697ab80e853d0f6ba14a55ab3c9f476 https://github.com/fossi-foundation/ciel-releases/releases/download/gf180mcu-e7a6777d157a9d94c7ac757457b9e4309e9e9000/common.tar.zst /tmp/gf.tar.zst
RUN mkdir /variants && tar --zstd -xf /tmp/gf.tar.zst -C /variants gf180mcuA/libs.tech/magic gf180mcuA/libs.tech/klayout

FROM hpretl/iic-osic-tools@sha256:cc1057d0d7a507368d0faf65348db2a75780299efacdab92c1e2a8ec3b262ad3
USER root
COPY --from=stack /variants/ /foss/pdks/
ENV PDK_ROOT=/foss/pdks TOOLS=/foss/tools SAK=/foss/tools/sak KLAYOUT_HOME=/headless/.klayout \
    PATH="/headless/.local/bin:/foss/tools/bin:/foss/tools/sak:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/foss/tools/klayout" \
    LD_LIBRARY_PATH="/foss/tools/klayout:/foss/tools/ngspice/lib:/foss/tools/iverilog/lib:/foss/tools/openems/lib" \
    PYTHONPATH="/headless/.local/lib/python3.12/site-packages:/usr/local/lib/python3.12/dist-packages:/usr/lib/python3/dist-packages:/foss/tools/klayout/pymod"
RUN set -eu; command -v magic; command -v klayout; command -v sak-drc.sh; command -v sak-pex.sh; \
    python3 -c 'import klayout.db as db; assert db.__version__ == "0.30.14"'; \
    for p in sky130A gf180mcuD gf180mcuA ihp-sg13g2; do \
        test -s "$PDK_ROOT/$p/libs.tech/magic/$p.magicrc"; \
        test -d "$PDK_ROOT/$p/libs.tech/klayout"; \
    done; \
    test -s /foss/pdks/gf180mcuA/libs.tech/klayout/tech/drc/gf180mcu.drc
LABEL org.opencontainers.image.source="https://github.com/Arcadia-1/circuit-bench-toolchains" \
      org.opencontainers.image.description="KLayout macro DRC and Magic RC extraction, four process stacks"
WORKDIR /work
ENTRYPOINT []
CMD ["bash"]
