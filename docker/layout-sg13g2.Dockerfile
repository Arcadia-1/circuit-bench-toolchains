# Optional worker overlay. Build the December layout base first.
ARG LAYOUT_BASE=circuit-bench-layout:2026.12
FROM ${LAYOUT_BASE}
USER root
# KLayout LVS bjt_connections.lvs connects emwind_drw to metal1_con.
# The ordinary npn13G2 window has no CONT. Preserve its dimensions and
# connect only its actual overlap with M1, independently of the base tap.
RUN set -eu; cd /foss/pdks/ihp-sg13g2/libs.tech/magic; \
    cat ../../COMMIT; \
    echo 'ff3a83b15365d6362885d4d58dd8daa9e7aa3b3de934f7546fc729ab47730803  ihp-sg13g2.tech' | sha256sum -c -; \
    echo '63674b844c075122ad4a21c43c71f8620bf2265423c754ddd6e1967364e21df3  ihp-sg13g2-cifin.tech' | sha256sum -c -; \
    echo 'c892c3cabec73520b3388cbfd9041d88741b3dfab67c39f42ced50cce9e05681  ihp-sg13g2-extract.tech' | sha256sum -c -; \
    awk '{print} $1=="pbc,*m1" && $2=="pbc,*m1" {print "  # Circuit-Bench modification: npn13G2 emitter window to overlapping M1."; print "  gec *m1"}' ihp-sg13g2.tech > candidate.tech; \
    echo 'd0267418d0e054504267d7ed3734da1f4423abaa601cac1a06a5f8d0ff88e781  candidate.tech' | sha256sum -c -; \
    mv candidate.tech ihp-sg13g2.tech
LABEL org.opencontainers.image.description="Experimental SG13G2 Magic emitter connectivity on the December layout stack"
