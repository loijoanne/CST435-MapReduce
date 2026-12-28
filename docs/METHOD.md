# From one pixel to a parallel benchmark

## What does this solve?

Suppose a photo archive needs a quick description of the lighting and detail in each category. We read each image once per trial, produce a small record, and add those records by category. We test whether more workers finish the same job sooner while preserving the results.

**MPI** is the communication library. A **rank** is the number of an MPI process. **MapReduce** describes how we form and combine the records. **Docker** runs the workers in separate containers on the selected VM. This is the data parallel option in Assignment 2.

## Where the data comes from

The [Imagenette 320 px dataset](https://github.com/fastai/imagenette) has 10 categories. The project uses its 9,469 training and 3,925 validation photos as one collection. There is no predictive model to train. The original folder labels are used as keys. Each JPEG keeps its original bytes. The local numeric name, original path, dimensions, split, class and SHA-256 digest appear in `image_index.csv`.

Rank 0 sorts the filenames, shuffles once using seed 435 and takes the first N entries. The 100 photos are also in the 1,000-photo batch. The same rule applies at larger sizes. These nested samples help compare worker counts on identical inputs. They are not independent samples of image content.

## A worked example you can demonstrate

Choose **Image stages → Church** in the included local dashboard. Open the 10,000-image batch in **Map & Reduce** and select **Church** and four workers.

1. **Partition.** Rank 0 gives the first path to rank 0, the next to rank 1 and so on, starting again at rank 0 after rank 3. Each worker receives 2,500 paths through `comm.scatter`. They read from the same read-only photo directory. For 11 photos the split would be 3, 3, 3 and 2.
2. **Map.** Worker code in `src/imaging.py` resizes photo `07600.jpg` to 256 × 256 pixels. It converts the image to grayscale and records the grayscale sum. A 5 × 5 Gaussian blur with sigma 1 reduces noise. Two 3 × 3 Sobel filters estimate horizontal and vertical brightness changes. Each absolute response is clipped to 8 bits and combined with equal weight. Pixels whose combined response is strictly greater than 50 become white in the mask.
3. **Emit.** The key is Church. The four values are one photo, 65,536 pixels, a grayscale sum of 6,915,178 and 6,448 edge pixels. That image has 9.84% edge pixels. Other images have their own records.
4. **Combine locally.** Every worker adds each record to the row for its key. All ranks use the same row order. The ten keys fit into a 10 × 4 integer array. At eight bytes per value that is 320 bytes of summary data per rank. MPI overhead, file paths and the later verification data add further traffic.
5. **Reduce.** `comm.Reduce` with `MPI.SUM` adds corresponding cells across workers. Row alignment groups equal keys, so this small fixed set of categories needs no general key sort. Rank 0 computes the final ratios after summing.

| Rank | All assigned photos | Church photos | Church edge pixels |
|---|---:|---:|---:|
| 0 | 2,500 | 246 | 3,531,645 |
| 1 | 2,500 | 244 | 3,613,220 |
| 2 | 2,500 | 248 | 3,431,226 |
| 3 | 2,500 | 264 | 3,815,937 |
| Total | 10,000 | 1,002 | 14,392,028 |

The denominator is 1,002 × 65,536 = 65,667,072 pixels. Church edge density is 100 × 14,392,028 / 65,667,072 = **21.92%**. Mean brightness is 6,900,795,868 / 65,667,072 = **105.09** on a 0–255 scale. Weighting by pixels gives the correct result even when ranks see different category counts.

These numbers are traceable to `example_local/examples/samples.csv`, `example_local/raw/contributions_4.csv` and `example_local/raw/categories_10000.csv` in the full package. The one-photo result and the category result answer different questions.

## How the comparison works

This is a **strong scaling** experiment. Fix the photos and change the worker count. In Docker mode, the controller first starts node1 alone, then adds node2, then adds node3 and node4. Rank 0 is both coordinator and worker. Every active container hosts one rank. Hostnames are checked at runtime. All containers share one VM's CPU, memory and disk. No second physical laptop is involved.

Each configuration receives one warmup followed by three measured runs by default. OpenCV uses one processing thread per rank and OpenCL is disabled. The one-worker baseline uses the same MPI image algorithm. It measures the benefit of adding workers relative to a one-rank program.

| Timed with MPI.Wtime | Kept outside the timer |
|---|---|
| Path splitting and distribution | Docker build, startup, SSH setup and MPI launch |
| JPEG reads, decoding, filters and local counts | Input file verification and the initial shuffle |
| Per-photo Sobel and mask fingerprints | Gathering audit records and comparing outputs |
| Sum reduction and final synchronization | Derived ratios, CSV files, sample images and charts |

Each process times its own interval after a start barrier. The trial duration is the maximum elapsed time across the ranks. Adding all rank durations would count simultaneous work multiple times. The last stage includes synchronization and waiting, so it cannot isolate network cost.

### Metrics

Let N be the number of images, P the number of workers and T(P) the median elapsed seconds for that batch and worker count.

| Quantity | Calculation | Meaning |
|---|---|---|
| Speedup | T(1) / T(P) | How many times faster the same work finishes |
| Efficiency | 100 × speedup / P | Speedup relative to ideal linear scaling |
| Throughput | N / T(P) | Images completed per second |
| Time saved | 100 × (1 − T(P) / T(1)) | Percentage reduction in elapsed time |
| Range | Minimum through maximum measured time | Variation across the recorded trials |

### How correctness is checked

- The input verifier hashes every JPEG and checks filenames and split sizes.
- Each trial compares file and category membership with the expected list. Missing and duplicated records fail the check.
- A separate Python summation recomputes category totals from the per-file records and compares them with the MPI reduction.
- Every trial must match the one-rank warmup for each file's pixel count, intensity sum, edge count and combined Sobel and mask fingerprint. The report also validates rank counts, hostnames, trial completeness and summary inputs.
- Reproducibility alone cannot prove the underlying filter is correct. Unit tests include flat black and white images, a sharp step, an exact threshold, uneven batches, invalid outputs and known performance calculations.

## Reading the local example critically

On the shared Linux host, 10,000 images took a median 32.67 s with one process, 18.01 s with two and 12.54 s with four. Four processes achieved 2.61× speedup, 65.2% efficiency and about 798 images/s. All 36 measured trials passed the output checks.

At 5,000 images, the two-process range was 7.67–9.13 s and the four-process range was 6.88–9.88 s. Four had a lower median, but the ranges overlap. At 1,000 images the two-process efficiency was 111.5%. Keep that point visible. Three runs cannot identify its cause. Investigate by repeating the test, recording CPU and storage load and comparing rank timings.

This example used one shared environment with CPU binding disabled. The launcher could not discover the full CPU topology. Other activity, file caching and the fixed order of worker counts can affect timings. A cloud VM may also have CPU credits or shared disk limits. Evidence from one VM supports conclusions about that configuration only. The fixed threshold and square resizing also affect edge density. Treat the category results as descriptive measurements of the selected photographs.

## Reading and attribution

- [Jeremy Howard, fast.ai, Imagenette](https://github.com/fastai/imagenette) and [dataset catalogue](https://www.tensorflow.org/datasets/catalog/imagenette)
- [Dean and Ghemawat, MapReduce, OSDI 2004](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)
- [OpenCV, Sobel derivatives](https://docs.opencv.org/4.x/d2/d2c/tutorial_sobel_derivatives.html)
- [mpi4py tutorial, collective communication](https://mpi4py.github.io/mpi4py/stable/html/tutorial.html)
- [Open MPI, launching with SSH](https://docs.open-mpi.org/en/v5.0.7/launching-apps/ssh.html)
- [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/)

Record the versions used by your group and cite the documentation you actually consult.
