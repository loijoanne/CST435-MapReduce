# CST435 – Parallel and Cloud Computing
## Project 1: Parallel Image Processing Using MapReduce and MPI

## 1. Project Overview

This project implements a parallel image processing system using the **MapReduce programming model** and **Message Passing Interface (MPI)** to process the Imagenette 320 image dataset.

Processing large collections of images can be time-consuming, particularly when multiple image processing operations are performed sequentially. To address this challenge, this project distributes image processing tasks across multiple workers using MPI, allowing images to be processed concurrently.

The system uses **Python and OpenCV** to process images through resizing, grayscale conversion, Gaussian blurring, and Sobel edge detection. It calculates two image characteristics:

- **Average Brightness:** Measures the overall brightness of an image.
- **Edge Density:** Measures the proportion of edge pixels in an image, indicating the amount of visual detail.

The processed results are aggregated by image category using the MapReduce approach.

Docker containers provide isolated processing environments, while Docker Compose manages the container configurations. The system is deployed on a single Microsoft Azure Virtual Machine (VM), where different container configurations are tested to evaluate the performance of parallel processing.

The project compares configurations using **1, 2, and 4 Docker containers** to investigate how increasing the number of workers affects execution time, speedup, throughput, and processing consistency.

## 2. Project Objectives

The main objectives are:

1. To develop an image processing application using OpenCV and the MapReduce programming model to calculate average brightness and edge density.
2. To implement MPI-based parallel image processing using multiple Docker containers deployed on a Microsoft Azure Virtual Machine.
3. To evaluate the performance of 1, 2, and 4 container configurations using different dataset sizes.
4. To compare execution time, speedup, throughput, and processing correctness across different configurations.

## 3. Dataset and Image Processing

**Dataset:** Imagenette 320

| Description | Details |
|---|---|
| Total images | 13,394 |
| Number of categories | 10 |
| Original image resolution | 320 pixels |
| Processing resolution | 256 × 256 pixels |
| Image processing library | OpenCV |

### Image Processing Pipeline

Each image undergoes the following processing stages:

1. **Image Resizing:** Resizes the original image to 256 × 256 pixels.
2. **Grayscale Conversion:** Converts the colour image into a grayscale image.
3. **Gaussian Blurring:** Reduces image noise and unnecessary details.
4. **Sobel Edge Detection:** Identifies edges and boundaries within the image.
5. **Feature Calculation:** Calculates average brightness and edge density.

The resulting image statistics are grouped and aggregated according to their respective image categories.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| OpenCV | Image processing and feature extraction |
| NumPy | Numerical calculations and array operations |
| MPI (mpi4py) | Communication and coordination between parallel workers |
| MapReduce | Distributes image processing tasks and aggregates results |
| Docker | Provides isolated processing environments |
| Docker Compose | Builds and manages multiple containers |
| Microsoft Azure VM | Cloud environment for deploying and running experiments |

## 5. System Architecture

The system follows the MapReduce programming model.

### Map Phase
- The image dataset is divided into smaller workloads.
- MPI distributes image processing tasks among available workers.
- Each worker independently processes its assigned images.
- Average brightness and edge density are calculated for each image.

### Reduce Phase
- Results from all workers are collected.
- Image statistics are grouped by category.
- The system aggregates the results and generates the final statistical outputs.

### Performance Evaluation
The system evaluates three container configurations:

- 1 Docker container
- 2 Docker containers
- 4 Docker containers

All configurations run on the same Azure VM to maintain a consistent experimental environment.

## 6. Running the Project on Microsoft Azure VM

This section describes how to download the project, prepare the Azure Virtual Machine (VM), connect to the VM using an SSH private key, and execute the parallel image processing experiments.

### 6.1 Download the Project

1. Download the project ZIP file from the GitHub repository.
2. Extract the ZIP file on your local computer.
3. Locate the extracted project folder.
4. Ensure that the `key.pem` file provided when creating your Azure VM is available on your local computer.

Your local folder should contain the following:

```text
CST435_Project/
│
├── key.pem
└── project-folder/
    └── project.zip
```

Alternatively, keep `key.pem` and `project.zip` in the same directory for easier access.

**Important:** Keep your `key.pem` private. Do not upload it to GitHub or share it with others.

### 6.2 Azure VM Prerequisites

Before running the project, create or prepare an Ubuntu-based Azure Virtual Machine.

The recommended VM specifications are:

| Component | Recommended Configuration |
|---|---|
| Operating System | Ubuntu Linux 22.04 LTS or later |
| CPU | 4 vCPUs or more |
| RAM | 8 GB or more |
| Storage | Sufficient space for the dataset, Docker images and experimental results |
| Authentication | SSH private key (`.pem`) |
| Network | SSH access through port 22 |

The VM should have sufficient CPU and memory resources to support multiple Docker containers running MPI workers simultaneously.

**Note:** All container configurations (1, 2 and 4 containers) will run on the same Azure VM for a consistent performance comparison.

### 6.3 Connect to the Azure VM

Open PowerShell on your local computer and navigate to the directory containing your `key.pem` file.

For example:

```powershell
cd C:\Users\YourName\Desktop\CST435_Project
```

Ensure that the private key has the appropriate permissions. If necessary, use:

```powershell
icacls.exe key.pem /inheritance:r
icacls.exe key.pem /grant:r "$($env:USERNAME):(R)"
```

Connect to the Azure VM using SSH:

```powershell
ssh -i key.pem username@your-vm-public-ip
```

Replace:
- `username` with your Azure VM username.
- `your-vm-public-ip` with the public IP address of your Azure VM.

After successfully connecting, the terminal will display the Ubuntu VM command prompt.

### 6.4 Install the Required Software Packages

Before running the project, install the necessary software on the Ubuntu VM.

**Step 1: Update the package list**

```bash
sudo apt update
sudo apt upgrade -y
```

**Step 2: Install the basic required packages**

```bash
sudo apt install -y \
    unzip \
    wget \
    curl \
    ca-certificates \
    python3 \
    python3-pip
```

**Step 3: Install Docker Engine and Docker Compose**

Follow the official Docker installation guide for Ubuntu:

https://docs.docker.com/engine/install/ubuntu/

Install Docker Engine and the Docker Compose plugin.

**Step 4: Verify the installations**

```bash
python3 --version
docker --version
docker compose version
```

The project uses Docker to build the processing environment. Python packages and Open MPI dependencies are installed inside the Docker image during the build process.

Therefore, installing OpenCV, NumPy, mpi4py and Open MPI separately on the VM host is not required.

### 6.5 Upload the Project ZIP to the Azure VM

After connecting to the VM, open another PowerShell terminal on your local computer.

Navigate to the directory containing the project ZIP and private key:

```powershell
cd C:\Users\YourName\Desktop\CST435_Project
```

Transfer the project ZIP file to the Azure VM using SCP:

```powershell
scp -i key.pem project.zip username@your-vm-public-ip:~/
```

After the transfer completes, return to the SSH terminal connected to the Azure VM.

### 6.6 Extract the Project ZIP on the VM

Navigate to the home directory:

```bash
cd ~
```

Extract the uploaded ZIP file:

```bash
unzip project.zip
```

Navigate into the extracted project directory containing `lab.py` and `compose.yaml`:

```bash
cd project-folder
```

Verify that the required project files are available:

```bash
ls -la
```

If you uploaded the full ZIP containing the Imagenette 320 dataset, the dataset should already be included.

If you uploaded the smaller source ZIP without the image files, download the dataset using:

```bash
python3 lab.py download
```

### 6.7 Verify the VM Environment

Before executing the experiment, verify the installed software and available VM resources.

```bash
python3 --version
docker version
docker compose version
docker compose config --quiet
lscpu
free -h
df -h .
```

These commands verify the Python version, Docker installation, Docker Compose configuration, CPU specifications, available memory and disk space.

### 6.8 Run the Demo

Before conducting the actual benchmark, execute the demo to verify that the Docker environment and parallel processing system are working correctly.

```bash
python3 lab.py demo
```

The demo performs the following operations:

1. Verifies the dataset and image integrity.
2. Builds the Docker image.
3. Starts the required Docker containers.
4. Processes sample datasets of 8 and 100 images.
5. Tests the 1, 2 and 4 container configurations.
6. Checks the consistency of the generated results.

**Expected result:**

```text
All output checks passed
```

A dashboard HTML file will also be generated. The file can be downloaded and opened locally using a web browser.

### 6.9 Execute the Performance Benchmark

After the demo completes successfully, execute the full benchmark:

```bash
python3 lab.py benchmark
```

The benchmark evaluates four different dataset sizes:

| Experiment | Number of Images |
|---|---:|
| 1 | 100 |
| 2 | 1,000 |
| 3 | 5,000 |
| 4 | 10,000 |

Each dataset size is tested using three different Docker container configurations:

- 1 Docker container
- 2 Docker containers
- 4 Docker containers

Each configuration performs one warm-up run followed by three timed trials.

Therefore, the benchmark produces:

**4 dataset sizes × 3 container configurations × 3 timed trials = 36 measured trials.**

The benchmark records execution time, speedup, parallel efficiency, throughput, worker processing time and output consistency.

**Important:** Allow each benchmark to complete before starting another. Avoid running other CPU-intensive applications on the VM during the experiment.

### 6.10 Retrieve the Experimental Results

After the benchmark completes, the generated results will be stored in a timestamped directory:

```text
runs/
└── docker_benchmark_.../
    ├── dashboard.html
    ├── summary.csv
    ├── trials.csv
    ├── checks.csv
    ├── worker_times.csv
    ├── category_stats.csv
    ├── charts/
    ├── examples/
    └── raw/
```

To download the benchmark results, open a new PowerShell terminal on your local computer:

```powershell
scp -i key.pem -r username@your-vm-public-ip:~/project-folder/runs/docker_benchmark_... ./
```

Replace `docker_benchmark_...` with the actual benchmark directory name.

Once downloaded, open `dashboard.html` in your local browser to explore the experimental results, performance comparisons and image processing statistics.

## 7. Experimental Results and Output Files

The experimental results generated from the parallel image processing benchmark are included in this GitHub repository.

The results allow users to examine the performance of different Docker container configurations (1, 2 and 4 containers) across different dataset sizes.

### 7.1 Results Directory

The benchmark results are organised in the following directory:

```text
results
├── dashboard.html
├── summary.csv
├── trials.csv
├── checks.csv
├── worker_times.csv
├── category_stats.csv
├── charts/
├── examples/
└── raw/
```

### 7.2 Accessing the Results

To access the experimental results:

1. Open the `results/` directory in this GitHub repository.
2. Download `dashboard.html` and the associated result files.
3. Open `dashboard.html` using a web browser to explore the performance comparisons and image processing statistics.

**Note:** Download the HTML file rather than relying on GitHub's file preview. The dashboard is designed to be opened locally in a web browser.

### 7.3 Performance Analysis

The experimental results can be used to analyse:

- **Execution Time:** Compares the time required to process images using different container configurations.
- **Speedup:** Measures the performance improvement achieved through parallel processing.
- **Parallel Efficiency:** Evaluates how effectively additional workers utilise the available computing resources.
- **Throughput:** Measures the number of images processed per unit of time.
- **Processing Consistency:** Verifies whether different container configurations produce consistent image processing results.

These measurements provide the basis for evaluating the effectiveness and scalability of the MPI-based MapReduce implementation on Microsoft Azure.



## 8. Optional Experiments

Additional experiments can be conducted to investigate how the image resolution and number of benchmark repetitions affect processing performance.

### Increase the Number of Trials

```bash
python3 lab.py benchmark --repeats 5
```

### Increase Image Resolution

```bash
python3 lab.py benchmark --repeats 5 --side 512
```

### Process the Complete Dataset

```bash
python3 lab.py benchmark --sizes 100 1000 5000 10000 13394
```

For a fair comparison, maintain consistent dataset sizes, image processing settings, and benchmark repetitions across the configurations being evaluated.

## 9. Project Structure

```text
project/
│
├── lab.py
├── verify_data.py
├── export_source.py
├── compose.yaml
├── requirements.txt
│
├── src/
│   ├── download.py
│   ├── cluster.py
│   ├── records.py
│   ├── experiment.py
│   ├── imaging.py
│   ├── validation.py
│   ├── analysis.py
│   ├── charts.py
│   └── report.py
│
├── infra/
├── assets/
├── tests/
├── docs/
└── results
```

## 10. Expected Outcomes

Through this project, the system aims to demonstrate how MPI-based parallel processing can improve image processing performance by distributing workloads across multiple Docker containers.

The experimental results will be used to:

- Compare execution time across different container configurations.
- Evaluate speedup and parallel efficiency.
- Measure image processing throughput.
- Investigate the impact of workload distribution and communication overhead.
- Verify that parallel processing produces consistent statistical results across all configurations.

The results will help determine whether increasing the number of Docker containers improves processing performance and how effectively the available VM resources are utilized.

## 11. References

- MPI (Message Passing Interface): https://www.mpi-forum.org/
- OpenCV: https://opencv.org/
- Docker: https://www.docker.com/
- Microsoft Azure: https://azure.microsoft.com/
- Imagenette Dataset: Refer to [SOURCE.txt](SOURCE.txt) for the dataset source and details.

