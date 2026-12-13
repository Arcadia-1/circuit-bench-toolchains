# IIC-OSIC-TOOLS 2026.12, linux/amd64. No contest or scoring code.
FROM hpretl/iic-osic-tools@sha256:e0fc2b1efef48bd17e26dd449b71242325217ee3754967de7d8ca8b63a999b1c AS stack
USER root
ADD --checksum=sha256:a9127675e9e9e4966867c07bce8300288e84757e1578c6152a8dce290711f909 https://github.com/fossi-foundation/ciel-releases/releases/download/gf180mcu-18519922fbe66f4bb44388c662ab9bb1daa19f53/common.tar.zst /tmp/gf.tar.zst
RUN mkdir /variants && tar --zstd -xf /tmp/gf.tar.zst -C /variants gf180mcuA/libs.tech/magic gf180mcuA/libs.tech/klayout

FROM hpretl/iic-osic-tools@sha256:e0fc2b1efef48bd17e26dd449b71242325217ee3754967de7d8ca8b63a999b1c
USER root
COPY --from=stack /variants/ /foss/pdks/
# GF180A has three metals. Match the M2 bottom plate in mim_a.rb.
# The upstream slotting rule dereferences M4 even on a design without a MIM.
RUN set -eu; rule=/foss/pdks/gf180mcuA/libs.tech/klayout/tech/drc/rule_decks/mslot.rb; \
    echo "e13b27c8dbff98162a96a0f2483ab25f41666d8757ccfbb2ca72d9d85766bbce  $rule" | sha256sum -c -; \
    sed -i 's/(metal4_drawn \& fusetop)/(metal2_drawn \& fusetop)/' "$rule"; \
    grep -Fq '(metal2_drawn & fusetop)' "$rule"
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
