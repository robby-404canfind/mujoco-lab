FROM ubuntu:24.04

# Python, 가상환경, HTTPS 인증서와 화면을 그리는 Mesa 라이브러리
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-venv ca-certificates curl \
    libegl1 libegl-mesa0 libgl1 libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/lab
ENV VIRTUAL_ENV=/opt/lab
ENV PATH="/opt/lab/bin:$PATH"
COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir --only-binary=:all: -r /tmp/requirements.txt \
    && python -m pip check

# 모니터가 없는 컨테이너 안에서 그린 그림을 브라우저에 보냅니다.
ENV MUJOCO_GL=egl EGL_PLATFORM=surfaceless PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
RUN mkdir -p /runs && chown 1000:1000 /runs
WORKDIR /lab
USER 1000:1000
CMD ["python", "studio/server.py"]
