# CST435 · Parallel image statistics with MPI

**Research question.** For a fixed set of photos, how does adding Docker containers change the time needed to measure brightness and edge density by category? Do the workers produce exactly the same answers?

A photo archive could use these statistics to find categories with unusual lighting or lots of fine detail. This project measures those properties directly. It uses Python, OpenCV and a MapReduce calculation implemented with MPI. Docker provides the environment. Hadoop and Spark are unnecessary for this MPI option.

## 1. See the result before installing anything

In the **full ZIP**, extract everything and double-click **START_HERE.html**. Try the following in the local dashboard.

1. In **Image stages**, choose Church and follow one real image from colour to its binary edge mask.
2. In **Map & Reduce**, select 10,000 images and Church. Switch between 1, 2 and 4 workers. The partial counts change while the final total stays the same.
3. In **Performance**, switch the metric to speedup. Compare two batch sizes.
4. In **Categories**, compare the fraction of edge pixels for French horn and Golf ball. The difference describes the photographs in this sample. Background and lighting matter too.

The full ZIP includes 13,394 real Imagenette photos. The smaller source export omits the photos and local examples. Both packages use the same analysis code. See [Dataset source](SOURCE.txt), [Method](docs/METHOD.md) and [Report and video plan](docs/ASSESSMENT.md).

**Evidence boundary.** The included results came from real Open MPI jobs on one shared Linux host. The Compose configuration was checked, but the Docker engine and a cloud VM were unavailable during preparation. Collect your group's own container results on a private or public cloud before writing your conclusions.

## 2. Try a small run on Windows

One group member can operate the computer or VM while the others follow by screen sharing. A second laptop is unnecessary for the container comparison. You can also skip Windows setup and go directly to step 3.

1. Extract to a short local path such as `C:\CST435`. Open the folder containing `lab.py` and `compose.yaml` in VS Code.
2. Use [Python 3.10 or later](https://www.python.org/downloads/windows/) and [Docker Desktop with Linux containers](https://docs.docker.com/desktop/setup/install/windows-install/). Python packages and Open MPI are installed in the image during the first build.
3. For the **Virtual Machine Platform** installer error, follow the installer prompt. On a personal laptop with administrator access, run `wsl --install` in administrator PowerShell, restart Windows, then rerun Docker Desktop setup with WSL 2. If the device is managed, use your cloud VM or ask its administrator. [Microsoft WSL instructions](https://learn.microsoft.com/en-us/windows/wsl/install)
4. Start Docker Desktop. Choose **Terminal → New Terminal** in VS Code. Enter each command separately. Use `python` if your launcher uses that name instead of `py`.

```powershell
py --version
py lab.py verify
docker version
docker compose version
py lab.py demo
```

The full ZIP supports `verify` offline, even before Docker works. With a source export, run `py lab.py download` first. The demo checks all the input hashes, builds the image, then processes 8 and 100 photos using 1, 2 and 4 containers. The first build needs internet access for the base image and packages.

**Success** means the terminal prints “All output checks passed” and a path. Open that new `dashboard.html` in a browser. Each run gets a separate timestamped folder in `runs/`. You can share the HTML on its own. It contains all the data it needs.

## 3. Collect the assignment measurements on a cloud VM

Use one Linux VM on a private or public cloud, such as a university cloud or an existing Azure VM. This design compares containers on **one VM**. All containers share the VM's CPU capacity and storage. A VM with 4 or more vCPUs, 8 GB RAM and room for Docker images is a practical starting point. Record the actual resources. Use an approved VM within your budget.

1. Choose an Ubuntu VM with Python 3.10+ and [Docker Engine with the Compose plugin](https://docs.docker.com/engine/install/ubuntu/). Your account needs permission to run Docker. Use a Compose version that supports `up --wait` and `cp`. The lab publishes no host ports. Use your existing VM access method.
2. Upload the full ZIP with your usual file transfer tool and extract it on the VM. Alternatively, run `py export_source.py` on Windows and upload just the small source ZIP. Run `python3 lab.py download` in that extracted folder on the VM to fetch the official 320 px archive. The archive is checked before the JPEGs are extracted.
3. In the directory with `lab.py`, record the following details. Save the VM type and storage type from the cloud console as well. Hide addresses, subscription IDs and credentials before sharing screenshots.

```bash
python3 --version
docker version
docker compose version
docker compose config --quiet
lscpu
free -h
df -h .
```

4. Run the demo. If it passes, run the benchmark on the same VM with other demanding tasks stopped. Leave the terminal open. Wait for completion before starting a second run.

```bash
python3 lab.py demo
python3 lab.py benchmark
```

The benchmark uses 100, 1,000, 5,000 and 10,000 photos, with one warmup and three timed trials per configuration. There are 36 measured trials. The same input files and filter settings are used for all worker counts. You can add a short description with `--label "Group run on 4 vCPUs"` if accurate.

5. Download the entire new `runs/docker_benchmark_...` folder to your laptop. Keep the original files and open its `dashboard.html` locally. Save your evidence before releasing any VM. Check the provider's stop or deallocation procedure and continuing storage charges.

### Files to use in your discussion

| File inside your run | What it shows |
|---|---|
| `docker_ps_1.txt`, `docker_ps_2.txt`, `docker_ps_4.txt` | Running Compose services for each configuration |
| `raw/placement_4.json`, `run.json` | MPI hostnames, software versions, test settings and start time |
| `checks.csv`, `trials.csv` | Coverage, output matches, trial durations and reference fingerprints |
| `summary.csv` | Median, range, speedup, efficiency and throughput |
| `worker_times.csv` | Time spent distributing paths, processing images, reducing and waiting |
| `category_stats.csv`, `raw/contributions_4.csv` | Category totals and each rank's contribution in trial 1 |
| `examples/`, `charts/` | Five image stages per available category and five high-resolution report figures |
| `dashboard.html` | Interactive offline demonstration based on that run |

### Optional experiments

Change one factor at a time. If timings vary, repeat the full comparison with five timed trials. If time permits, test whether a higher image resolution changes the benefit of extra workers. Use matching batch sizes and repeat counts for both settings. Resizing changes image content, so compare correctness across worker counts **within each resolution**.

```bash
python3 lab.py benchmark --repeats 5
python3 lab.py benchmark --repeats 5 --side 512
```

To use the complete dataset, add `--sizes 100 1000 5000 10000 13394`. All settings are saved. The default edge threshold is 50.

## 4. Where to read the code

| File | Responsibility |
|---|---|
| `lab.py`, `verify_data.py`, `src/download.py` | Commands, dataset verification and optional download |
| `compose.yaml`, `infra/`, `src/cluster.py` | Build once, launch services, verify connections, run MPI and retrieve results |
| `src/records.py`, `src/experiment.py` | Reproducible file split, MPI operations, timers and logs |
| `src/imaging.py`, `src/validation.py` | Map, local totals, output checks and final statistics |
| `src/analysis.py`, `src/charts.py`, `src/report.py`, `assets/` | Validate evidence, calculate metrics and create the dashboard |
| `tests/` | Small, deterministic checks with known answers |

For a **local Linux development run only**, use Python 3.12 with Open MPI installed and a virtual environment. Run as a regular user. These commands are optional when using Docker.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python lab.py demo --local
```

The `--local` flag launches MPI processes directly on one host. Leave this flag off for the required cloud container comparison.

## 5. Recover from a failed run

- **No Docker server shown by `docker version`** — start Docker Desktop or the Linux Docker service. Check that the engine uses Linux containers.
- **Missing or changed JPEGs** — check that the ZIP was fully extracted. Move an incomplete `data` folder to a backup location and run `python3 lab.py download` or re-extract a fresh copy.
- **Previous lab exists** — inspect `docker compose ps -a` and `docker compose logs` from this folder. The project name is `cst435mapreduce`. Run only one copy at a time.
- **Interrupted benchmark** — the launcher retains the containers for diagnosis. If the printed directory exists, use `docker compose cp node1:/tmp/RUN_NAME/. recovered/` with the actual run name and an empty recovery folder. Save needed evidence first. After confirming no other group member is using this lab, run `docker compose down --volumes` in this project to remove its containers and temporary public key volume. Your host photos and results remain in place. A successful run performs this cleanup itself.
- **Placement or output check failed** — keep the log. Check `compose.yaml`, the shared input folder and the printed host list. Repeat the complete run after fixing the problem. Exclude incomplete folders from your performance claims.

## 6. Attach the source

Run `py export_source.py` on Windows or `python3 export_source.py` on Linux after final edits. It creates a small timestamped ZIP of the code, configuration, guides and image index. It omits all photos and generated results. Inspect the ZIP and include any extra project files you added outside the listed source folders. Attach the source and your own evidence as required by the course. Cite software and data, and disclose AI assistance according to the course rules.
