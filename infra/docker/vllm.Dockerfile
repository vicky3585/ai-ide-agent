# vLLM Dockerfile with CUDA Support
# Optimized for RTX 3060 (12GB VRAM)
# Target models: Mistral-7B, CodeLlama-7B, DeepSeek-Coder-6.7B

FROM nvidia/cuda:12.1.0-devel-ubuntu22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV CUDA_HOME=/usr/local/cuda

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3.11-dev \
    python3-pip \
    git \
    wget \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set Python 3.11 as default
RUN update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1

# Upgrade pip
RUN python3 -m pip install --no-cache-dir --upgrade pip setuptools wheel

# Install PyTorch with CUDA 12.1 support
RUN pip install --no-cache-dir \
    torch==2.1.2 \
    torchvision==0.16.2 \
    torchaudio==2.1.2 \
    --index-url https://download.pytorch.org/whl/cu121

# Install vLLM
# Using specific version for stability
RUN pip install --no-cache-dir vllm==0.2.7

# Install additional dependencies
RUN pip install --no-cache-dir \
    transformers>=4.36.0 \
    accelerate>=0.25.0 \
    sentencepiece>=0.1.99 \
    protobuf>=4.25.0 \
    ray>=2.9.0 \
    fastapi>=0.108.0 \
    uvicorn[standard]>=0.25.0 \
    httpx>=0.25.0

# Create app directory
WORKDIR /app

# Copy health check script
COPY vllm-healthcheck.py /app/healthcheck.py

# Create model cache directory
RUN mkdir -p /root/.cache/huggingface

# Set environment variables for optimal RTX 3060 performance
ENV VLLM_USE_MODELSCOPE=False
ENV CUDA_VISIBLE_DEVICES=0
ENV VLLM_ALLOW_LONG_MAX_MODEL_LEN=1

# GPU Memory optimization for 12GB VRAM
ENV PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512

# Default model (can be overridden)
ENV MODEL_NAME=deepseek-ai/deepseek-coder-6.7b-instruct
ENV MODEL_MAX_LENGTH=4096
ENV GPU_MEMORY_UTILIZATION=0.90
ENV MAX_NUM_SEQS=16
ENV TENSOR_PARALLEL_SIZE=1

# Expose vLLM API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python3 /app/healthcheck.py || exit 1

# Start vLLM server
CMD python3 -m vllm.entrypoints.openai.api_server \
    --model ${MODEL_NAME} \
    --host 0.0.0.0 \
    --port 8000 \
    --max-model-len ${MODEL_MAX_LENGTH} \
    --gpu-memory-utilization ${GPU_MEMORY_UTILIZATION} \
    --max-num-seqs ${MAX_NUM_SEQS} \
    --tensor-parallel-size ${TENSOR_PARALLEL_SIZE} \
    --trust-remote-code \
    --disable-log-requests
