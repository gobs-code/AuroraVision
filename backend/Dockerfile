FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for Pillow, rembg (opencv), and Chinese fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    fonts-noto-cjk \
    fonts-noto-cjk-extra \
    ffmpeg \
    wget \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir yt-dlp

# Download bold/heavy Chinese fonts for professional text overlays
RUN mkdir -p /usr/share/fonts/custom && \
    wget -q -O /usr/share/fonts/custom/AlibabaPuHuiTi-Bold.ttf \
    "https://raw.githubusercontent.com/AlibabaDesign/AlibabaPuHuiTi/master/AlibabaPuHuiTi-3-65-Medium/AlibabaPuHuiTi-3-65-Medium.ttf" || true && \
    fc-cache -f 2>/dev/null || true

# 使用阿里云 pip 镜像加速
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    -i https://mirrors.aliyun.com/pypi/simple/ \
    --trusted-host mirrors.aliyun.com \
    --timeout 120 --retries 3

# Pre-download rembg u2net model during build (not at runtime)
RUN python -c "from rembg import new_session; new_session('u2net')"

COPY . .

RUN mkdir -p uploads generated data

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
