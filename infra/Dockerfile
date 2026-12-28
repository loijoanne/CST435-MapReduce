FROM python:3.12-slim-bookworm
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    openmpi-bin libopenmpi3 openssh-client openssh-server libgomp1 util-linux \
    && rm -rf /var/lib/apt/lists/* && rm -f /etc/ssh/ssh_host_* \
    && useradd --create-home --shell /bin/bash --password '*' student
WORKDIR /work
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY assets/ assets/
COPY image_index.csv .
COPY infra/*.sh infra/
RUN sed -i 's/\r$//' infra/*.sh && mkdir -p /public
CMD ["/bin/sh", "/work/infra/start.sh"]
