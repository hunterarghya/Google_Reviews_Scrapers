FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libnss3 libdbus-1-3 libxcb1 wget unzip jq ca-certificates socat \
    && rm -rf /var/lib/apt/lists/*

# Manually download and install chromedriver 147 to match the host Chrome version
RUN LATEST=$(wget -qO- https://googlechromelabs.github.io/chrome-for-testing/latest-versions-per-milestone-with-downloads.json | jq -r '.milestones["147"].version') && \
    wget -q "https://storage.googleapis.com/chrome-for-testing-public/$LATEST/linux64/chromedriver-linux64.zip" && \
    unzip chromedriver-linux64.zip && \
    mv chromedriver-linux64/chromedriver /usr/local/bin/ && \
    chmod +x /usr/local/bin/chromedriver && \
    rm -rf chromedriver-linux64*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD sh -c "socat TCP-LISTEN:9224,fork TCP:host.docker.internal:9223 & python -u main.py"