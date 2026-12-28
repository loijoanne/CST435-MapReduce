# CST435 Assignment 2 · Group checklist

The brief asks teams of 3–5 to compare one computer or container with multiple computers or containers on a private or public cloud. The project follows the Python MPI option and uses a MapReduce calculation. The comparison is **one cloud VM running 1, 2 and 4 containers**. Four containers on this VM still share the same physical resources.

The assignment is worth 20% of the course mark. The report is due on eLearning on **Thursday, 31 December 2026**. The report limit is **10 pages** and the recorded group demonstration limit is **15 minutes**. The brief allows a journal format, USM thesis format or your own layout. The allocations below are suggestions.

## Suggested report plan

| Pages | Question to answer | Evidence from your work |
|---|---|---|
| 1 | Why process photo archives in parallel? | Problem, aim, research question and a short summary of the measured result |
| 2 | What data did we process? | Dataset link, original splits, sample selection, one original photo and its category |
| 3 | What did we install and who did each task? | Actual names, roles, installation steps, software versions and one problem you solved |
| 4 | Where did the program run? | Cloud provider, VM type, vCPUs, RAM, storage, OS, Docker status and MPI hostnames |
| 5 | How does the algorithm work? | One mapper record, one row per category, an example sum across ranks and the five image stages |
| 6 | How did we keep the comparison fair? | Identical inputs, worker counts, warmup, trials, timing boundary and output checks |
| 7 | What changed as we added workers? | Timing chart with ranges and a table of selected medians and speedups |
| 8 | Why might performance change? | Efficiency or throughput figure plus a worker timing breakdown for a specific trial |
| 9 | What did we learn? | One surprising observation, supporting values, limitations, group experience and conclusion |
| 10 | Where did the materials come from? | References, dataset credit and relevant disclosures |

Keep captions readable. Use units on every axis. State which figures use the median of all trials and which use one trial. Attach the source code separately as requested. Include any cover or contents page within the limit unless the lecturer permits an exception.

## What to capture while the program runs

- Capture the cloud VM configuration with personal and account details hidden. Record the actual VM type, CPU capacity, memory and storage.
- Keep the terminal command and the printed placement lists. Show one, two and four **different container names** with one MPI rank per container. Back up the full results folder.
- Keep `checks.csv` and show that output matches for each batch. Use the deployment files and dashboard from the same run.
- Pick one photo and trace its category through a four-worker sum. Identify what is sent during scatter, reduction and the later audit.
- Record the failed attempts or configuration changes that actually happened. Explain how you confirmed a fix worked.

## Discussion prompts for a stronger analysis

1. At each batch size, which configuration has the shortest median? Compute at least one speedup by hand and compare with the table.
2. Do four workers improve time enough to justify using them? Compare the extra gain from 2 to 4 with the gain from 1 to 2. Include the full ranges when medians are close.
3. Look at one slow trial in `worker_times.csv`. Did the ranks have equal photo counts? Was the slowest reading or mapping step much longer? A faster rank may spend more time waiting at the final barrier.
4. If you suspect CPU or disk contention, state what observation supports it and what extra measurement would confirm it. Do not treat a wait time as proof of a network bottleneck.
5. Does your conclusion hold on another VM or at another image size? Discuss shared resources, cache effects, the fixed run order and the small number of trials. An optional second resolution can test one hypothesis.

## Suggested 13-minute video

| Time | What to show |
|---|---|
| 00:00–01:00 | State the research question and introduce the group. |
| 01:00–02:30 | Show a real Imagenette photo and the source index. Explain brightness and edge density. |
| 02:30–04:00 | Show the cloud VM and Docker configuration. Start the small demo on an already built image. |
| 04:00–06:30 | Trace a photo through `map_image`, local combination and `MPI.SUM`. |
| 06:30–08:00 | Show the hostnames, terminal output and correctness checks. |
| 08:00–11:00 | Open the saved cloud benchmark. Compare two batch sizes and explain one speedup and one worker time chart. |
| 11:00–13:00 | Explain an unexpected result, an actual difficulty and the conclusion. |

Run the full benchmark before recording. Label the short live demo and the earlier full benchmark clearly. Keep the final recording under 15 minutes.

## Working together online

One member can share their screen to operate the cloud VM. For a group of four, one person can document deployment, another can trace the algorithm and data, a third can check trial data and calculate the metrics, and the fourth can coordinate the report and demonstration. For three members, combine writing with the technical roles. A fifth member can reproduce one test and review the evidence. Report the real division of work.

Before submission, open the final report, recording and source ZIP on another device. Make sure your team can explain the code, the graphs and the limitations in your own words. The supplied local results are practice material. Use your own cloud results for the assignment.
