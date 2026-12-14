"""Print a candidate Dockerfile. Keep the stock ngspice recipe and image pins intact."""

import hashlib
from pathlib import Path

BASE = "0756defe5afa64fc4426c1ba59a4ae579896195e1d05811e41834e86257c7496"
HERE = Path(__file__).resolve().parent


def candidate(data):
    if hashlib.sha256(data).hexdigest() != BASE:
        raise ValueError("Review the new ngspice recipe before patching")
    return (
        data.decode()
        .replace("      gperf ", "      patch gperf ", 1)
        .replace(
            "RUN curl ",
            "COPY docker/ngspice-diode-soa.patch /tmp/soa.patch\nRUN curl ",
            1,
        )
        .replace(
            " && cd /tmp/ngspice-build",
            " && patch --batch --fuzz=0 -d /tmp/ngspice-src -p1 < /tmp/soa.patch \\\n && cd /tmp/ngspice-build",
            1,
        )
        .replace(
            "CMD [", 'LABEL org.circuit-bench.ngspice.diode-soa="candidate"\nCMD [', 1
        )
    )


if __name__ == "__main__":
    print(candidate((HERE / "ngspice.Dockerfile").read_bytes()), end="")
