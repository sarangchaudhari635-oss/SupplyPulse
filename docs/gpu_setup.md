# GPU Setup Guide — NVIDIA RAPIDS on Google Cloud

This guide walks you through setting up a GPU-enabled VM for SupplyPulse AI.

## Option A: GCE VM with NVIDIA L4 GPU

### 1. Create the VM

```bash
gcloud compute instances create supplypulse-gpu \
  --project=project-5bb9f6e9-bc3c-41b7-9aa \
  --zone=asia-southeast1-b \
  --machine-type=g2-standard-4 \
  --accelerator=type=nvidia-l4,count=1 \
  --image-family=common-cu123-debian-11-gpu \
  --image-project=deeplearning-platform-release \
  --boot-disk-size=100GB \
  --scopes=cloud-platform \
  --metadata="install-nvidia-driver=True"
```

### 2. SSH into the VM

```bash
gcloud compute ssh supplypulse-gpu --zone=asia-southeast1-b
```

### 3. Install RAPIDS

```bash
# Create conda env with RAPIDS
conda create -n rapids-24.06 -c rapidsai -c conda-forge -c nvidia \
    rapids=24.06 python=3.11 cuda-version=12.3 -y

conda activate rapids-24.06

# Verify
python -c "import cudf; print(cudf.__version__)"
python -c "import cuml; print(cuml.__version__)"
```

### 4. Clone project and install deps

```bash
git clone <your-repo-url> SupplyPulse
cd SupplyPulse
pip install -r requirements.txt
```

### 5. Run the benchmark

```bash
python run_pipeline.py --local --rows 500000
# or
bash pipeline/benchmark.sh --local
```

---

## Option B: Vertex AI Workbench

### 1. Create a managed notebook

```bash
gcloud notebooks instances create supplypulse-nb \
  --project=project-5bb9f6e9-bc3c-41b7-9aa \
  --location=asia-southeast1-b \
  --machine-type=n1-standard-4 \
  --accelerator-type=NVIDIA_TESLA_T4 \
  --accelerator-core-count=1 \
  --vm-image-project=deeplearning-platform-release \
  --vm-image-family=common-cu123-notebooks
```

### 2. Open the notebook, upload the project, and run

---

## Verifying GPU Acceleration

```python
import cudf
import pandas as pd
import time

# Generate test data
n = 1_000_000
pdf = pd.DataFrame({"a": range(n), "b": range(n)})

# CPU timing
t0 = time.time()
pdf["c"] = pdf["a"] + pdf["b"]
cpu_time = time.time() - t0

# GPU timing
gdf = cudf.DataFrame({"a": range(n), "b": range(n)})
t0 = time.time()
gdf["c"] = gdf["a"] + gdf["b"]
gpu_time = time.time() - t0

print(f"CPU: {cpu_time:.4f}s, GPU: {gpu_time:.4f}s, Speedup: {cpu_time/gpu_time:.1f}x")
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `nvidia-smi` not found | Run `sudo apt install nvidia-driver-535` |
| cuDF import error | Ensure conda env is activated |
| Out of GPU memory | Reduce batch size or use `g2-standard-8` |
| BigQuery auth error | Run `gcloud auth application-default login` |
