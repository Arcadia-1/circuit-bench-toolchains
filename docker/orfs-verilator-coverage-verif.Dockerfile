# Layered upgrade on top of the validated amd64 orfs-verilator-coverage:1.0.0 image
# (OpenROAD 26Q3, full ORFS/ASAP7, Yosys 0.68, KLayout 0.30.7, Verilator 5.050).
# Preserves system Python 3.10 / libpython3.10.so for OpenROAD while adding an isolated
# Python 3.12 verification environment (/opt/verif-venv) on PATH with:
#   - cocotb 2.1.0, pyuvm 5.0.0, cocotb-coverage 2.0, pytest, click
#   - Icarus Verilog (iverilog / vvp)
#   - Z3 SMT solver + SymbiYosys (sby)
ARG BASE_IMAGE=ghcr.io/arcadia-1/circuit-bench-orfs-verilator-coverage:1.0.0@sha256:3046cb6ea2fa3273d24e853a4a1a9d87a9670d46554d55e66ef79dc465072c5a
FROM ghcr.io/astral-sh/uv:0.6.14 AS uvbin
FROM ${BASE_IMAGE}

ARG IMAGE_VERSION=1.2.0
ARG SBY_COMMIT=b21f778333efc1e7c33fe22b56d43f87e4f759d4

LABEL org.opencontainers.image.title="Circuit-Bench full ORFS with Python 3.12, Verilator, Icarus, Formal SBY/Z3, and pyuvm"
LABEL org.opencontainers.image.description="Pinned ORFS RTL-to-GDS + Verilator 5.050 coverage + Icarus Verilog + SymbiYosys/Z3 + Python 3.12 cocotb 2.1/pyuvm 5.0/cocotb-coverage 2.0"
LABEL org.opencontainers.image.source="https://github.com/Arcadia-1/circuit-bench-toolchains"
LABEL org.opencontainers.image.version="${IMAGE_VERSION}"

COPY --from=uvbin /uv /uvx /usr/local/bin/

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        iverilog \
        z3 \
    && rm -rf /var/lib/apt/lists/*

ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python
RUN uv python install 3.12 \
    && uv venv /opt/verif-venv --python 3.12 \
    && uv pip install --python /opt/verif-venv/bin/python \
        click \
        cocotb==2.1.0 \
        pyuvm==5.0.0 \
        cocotb-coverage==2.0 \
        pytest

ENV PATH="/opt/verif-venv/bin:${PATH}"

RUN git init /tmp/sby \
    && git -C /tmp/sby remote add origin https://github.com/YosysHQ/sby.git \
    && git -C /tmp/sby fetch --depth 1 origin "${SBY_COMMIT}" \
    && git -C /tmp/sby checkout --detach FETCH_HEAD \
    && test "$(git -C /tmp/sby rev-parse HEAD)" = "${SBY_COMMIT}" \
    && make -C /tmp/sby install PREFIX=/usr/local \
    && rm -rf /tmp/sby

RUN set -eu; \
    openroad -version; \
    yosys -V; \
    command -v klayout; \
    verilator --version | grep -F "5.050"; \
    verilator_coverage --version; \
    iverilog -V | head -n 1; \
    vvp -V | head -n 1; \
    z3 --version; \
    sby --version; \
    python3 --version | grep -F "3.12"; \
    python3 -c "import cocotb, pyuvm, cocotb_coverage, pytest; assert cocotb.__version__ == '2.1.0'; print('OK', cocotb.__version__, pyuvm.__version__)"

WORKDIR /OpenROAD-flow-scripts/flow
CMD ["/bin/bash"]
