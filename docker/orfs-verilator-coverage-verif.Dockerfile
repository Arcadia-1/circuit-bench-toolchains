# Layered upgrade on top of the validated amd64 orfs-verilator-coverage:1.0.0 image
# (OpenROAD 26Q3, full ORFS/ASAP7, Yosys 0.68, KLayout 0.30.7, Verilator 5.050).
# Adds open-source simulation, formal verification, and Python UVM verification tools:
#   - Icarus Verilog (iverilog / vvp)
#   - Z3 SMT solver + SymbiYosys (sby)
#   - cocotb 2.1.0, pyuvm 5.0.0, cocotb-coverage 2.0, pytest
ARG BASE_IMAGE=ghcr.io/arcadia-1/circuit-bench-orfs-verilator-coverage:1.0.0@sha256:3046cb6ea2fa3273d24e853a4a1a9d87a9670d46554d55e66ef79dc465072c5a
FROM ${BASE_IMAGE}

ARG IMAGE_VERSION=1.1.0
ARG SBY_COMMIT=b21f778333efc1e7c33fe22b56d43f87e4f759d4

LABEL org.opencontainers.image.title="Circuit-Bench full ORFS with Verilator, Icarus, Formal SBY/Z3, and pyuvm"
LABEL org.opencontainers.image.description="Pinned ORFS RTL-to-GDS + Verilator 5.050 coverage + Icarus Verilog + SymbiYosys/Z3 + cocotb/pyuvm/cocotb-coverage"
LABEL org.opencontainers.image.source="https://github.com/Arcadia-1/circuit-bench-toolchains"
LABEL org.opencontainers.image.version="${IMAGE_VERSION}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        iverilog \
        python3-click \
        python3-pip \
        z3 \
    && rm -rf /var/lib/apt/lists/* \
    && pip3 install --no-cache-dir \
        cocotb==1.9.2 \
        pyuvm==5.0.0 \
        cocotb-coverage==1.2.0 \
        pytest

RUN git init /tmp/sby \
    && git -C /tmp/sby remote add origin https://github.com/YosysHQ/sby.git \
    && git -C /tmp/sby fetch --depth 1 origin "${SBY_COMMIT}" \
    && git -C /tmp/sby checkout --detach FETCH_HEAD \
    && test "$(git -C /tmp/sby rev-parse HEAD)" = "${SBY_COMMIT}" \
    && make -C /tmp/sby install PREFIX=/usr/local \
    && rm -rf /tmp/sby

RUN set -eu; \
    command -v openroad; \
    command -v yosys; \
    command -v klayout; \
    verilator --version | grep -F "5.050"; \
    verilator_coverage --version; \
    iverilog -V | head -n 1; \
    vvp -V | head -n 1; \
    z3 --version; \
    sby --version; \
    python3 -c "import cocotb, pyuvm, cocotb_coverage, pytest; print('cocotb', cocotb.__version__, 'pyuvm', pyuvm.__version__)"

WORKDIR /OpenROAD-flow-scripts/flow
CMD ["/bin/bash"]
