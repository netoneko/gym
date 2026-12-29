FROM alpine:latest
RUN apk add --no-cache bash curl python3 ca-certificates && mkdir -p /work
COPY goose /usr/local/bin/goose
COPY tools.py /opt/benchmark/tools.py
COPY instruction.md /opt/benchmark/instruction.md
COPY system.txt /opt/benchmark/system.txt
COPY entry.sh /opt/benchmark/entry.sh
WORKDIR /work
