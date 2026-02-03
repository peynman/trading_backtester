FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && \
    apt-get install -y \
        git \
        python3-pip \
        python3-dev \
        python3-opencv \
        libglib2.0-0

RUN pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

COPY requirements.txt requirements.txt
RUN pip3 install -r requirements.txt

COPY req1.txt req1.txt
RUN pip3 install -r req1.txt

COPY req2.txt req2.txt
RUN pip3 install -r req2.txt

COPY req3.txt req3.txt
RUN pip3 install -r req3.txt

COPY req4.txt req4.txt
RUN pip3 install -r req4.txt

# Install Playwright and dependencies
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN pip3 install playwright && \
    playwright install chromium --with-deps

RUN pip3 install 'influxdb-client[ciso]'

COPY req5.txt req5.txt
RUN pip3 install -r req5.txt

COPY req6.txt req6.txt
RUN pip3 install -r req6.txt

# Install TA-LIB
RUN apt install wget -y
RUN wget https://github.com/ta-lib/ta-lib/releases/download/v0.6.4/ta-lib_0.6.4_amd64.deb
RUN dpkg -i ta-lib_0.6.4_amd64.deb

COPY req7.txt req7.txt
RUN pip3 install -r req7.txt

# Install app dependencies
RUN mkdir /app
RUN mkdir /models
RUN mkdir /data

## set arbitary user in system with running users uid and gid
#### build with: --build-arg UID=$(id -u) --build-arg GID=$(id -g)
ARG UNAME=www-data
ARG UGROUP=www-data
ARG UID=1000
ARG GID=1001
RUN usermod  --uid $UID $UNAME
RUN groupmod --gid $GID $UGROUP

## finish creating environment
USER www-data


WORKDIR /app

CMD ["/entrypoint.sh"]
