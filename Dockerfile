FROM ubuntu:24.04

# Python, venv, CA certificates and Mesa rendering libraries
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

# Render offscreen and send the frames to the browser.
ENV MUJOCO_GL=egl EGL_PLATFORM=surfaceless PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
RUN mkdir -p /runs && chown 1000:1000 /runs
WORKDIR /lab
USER 1000:1000
CMD ["python", "studio/server.py"]
