"""Publication-size figures derived only from validated rows."""

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID = "#112d42", "#486174", "#d9e4e7"
PALETTE = ["#007969", "#315aa3", "#bc5523", "#813b82", "#637515", "#a32f56"]
MARKERS = ["o", "s", "^", "D", "v", "P"]
WORKER = ["#879dab", "#2772a0", "#007969"]


def axis(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["left", "right", "top"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0, pad=7)
    ax.yaxis.label.set_color(MUTED)
    ax.xaxis.label.set_color(MUTED)


def finish(fig, path, subtitle):
    fig.text(0.04, 0.027, subtitle, fontsize=9, color=MUTED)
    fig.savefig(path, dpi=210, facecolor="white")
    plt.close(fig)


def plural(unit):
    return "processes" if unit == "process" else "containers"


def plot_time(folder, groups, unit, footer):
    nrows = math.ceil(len(groups) / 2)
    fig, axes = plt.subplots(nrows, 2, figsize=(10, 2.55 * nrows + 1.5), squeeze=False)
    fig.subplots_adjust(
        left=0.09,
        right=0.98,
        top=1 - 0.91 / (2.55 * nrows + 1.5),
        bottom=0.85 / (2.55 * nrows + 1.5),
        wspace=0.28,
        hspace=0.66,
    )
    fig.text(
        0.04,
        1 - 0.30 / (2.55 * nrows + 1.5),
        "Batch time in seconds",
        fontsize=16,
        weight="bold",
        color=INK,
        va="center",
    )
    for ax, (n, rows) in zip(axes.flat, groups.items()):
        axis(ax)
        xs = range(len(rows))
        y = [r["median_s"] for r in rows]
        bounds = [
            [r["median_s"] - r["min_s"] for r in rows],
            [r["max_s"] - r["median_s"] for r in rows],
        ]
        ax.bar(xs, y, color=WORKER, width=0.62, yerr=bounds, capsize=4, ecolor=INK)
        ax.set_xticks(
            list(xs),
            [f"{r['workers']} {plural(unit) if r['workers'] > 1 else unit}" for r in rows],
        )
        ax.set_title(f"{n:,} images", loc="left", fontsize=11, color=INK, weight="bold")
        ax.set_ylim(0, max(r["max_s"] for r in rows) * 1.32)
        for x, r in enumerate(rows):
            ax.annotate(
                f"{r['median_s']:.4g}",
                (x, r["max_s"]),
                xytext=(0, 6),
                textcoords="offset points",
                ha="center",
                color=INK,
                fontsize=10,
            )
    for unused in list(axes.flat)[len(groups) :]:
        unused.axis("off")
    finish(
        fig,
        folder / "time.png",
        footer + "   /   Median and full range. Each panel uses its own scale.",
    )


def plot_scaling(folder, groups, unit, footer, field, title, ylabel, name):
    fig, ax = plt.subplots(figsize=(9.6, 5.5))
    fig.subplots_adjust(left=0.12, right=0.76, top=0.84, bottom=0.22)
    axis(ax)
    xs = [1, 2, 4]
    if field in ("speedup", "efficiency_pct"):
        ideal = xs if field == "speedup" else [100] * 3
        ax.plot(xs, ideal, linestyle="--", color="#697b88", lw=1.4, label="Ideal")
    for i, (n, rows) in enumerate(groups.items()):
        ax.plot(
            xs,
            [r[field] for r in rows],
            color=PALETTE[i % len(PALETTE)],
            marker=MARKERS[i % len(MARKERS)],
            markersize=7,
            linewidth=2,
            label=f"{n:,} images",
        )
    ax.set(xticks=xs, xlabel=plural(unit).capitalize(), ylabel=ylabel)
    ax.set_ylim(bottom=0)
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, labelcolor=INK)
    fig.text(0.04, 0.91, title, fontsize=16, weight="bold", color=INK)
    finish(fig, folder / name, footer)


def plot_categories(folder, rows, cfg, footer):
    data = sorted(rows[:-1], key=lambda r: float(r["edge_percent"]))
    labels = [r["category"] for r in data]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.8), sharey=True)
    fig.subplots_adjust(left=0.21, right=0.96, bottom=0.14, top=0.81, wspace=0.15)
    for ax, (field, title, color) in zip(
        axes,
        [
            ("edge_percent", "Edge pixels (%)", PALETTE[0]),
            ("brightness", "Mean grayscale (0 to 255)", PALETTE[1]),
        ],
    ):
        values = [float(r[field]) for r in data]
        axis(ax)
        ax.grid(False)
        ax.barh(labels, values, color=color, height=0.54)
        ax.set_xlim(0, 255 if field == "brightness" else max(1, max(values) * 1.26))
        ax.set_title(title, loc="left", fontsize=11, color=INK)
        for i, y in enumerate(values):
            ax.annotate(
                f"{y:.1f}",
                (y, i),
                xytext=(4, 0),
                textcoords="offset points",
                va="center",
                color=INK,
                fontsize=9,
            )
    n = int(rows[-1]["images"])
    fig.text(
        0.04,
        0.91,
        f"Image statistics by category   /   {n:,} photos",
        fontsize=16,
        weight="bold",
        color=INK,
    )
    finish(
        fig,
        folder / "categories.png",
        footer + f"   /   Edge rule: Sobel response above {cfg['threshold']}.",
    )


def charts(out, cfg, summary, groups):
    folder = out / "charts"
    folder.mkdir(exist_ok=True)
    unit = "container" if cfg["environment"] == "docker" else "process"
    source = "Docker Compose" if unit == "container" else "Local MPI on one host"
    footer = f"{source}   /   {cfg['repeats']} timed runs per setup   /   {cfg['side']} × {cfg['side']} px"
    batches = {n: [r for r in summary if r["images"] == n] for n in cfg["sizes"]}
    plot_time(folder, batches, unit, footer)
    for spec in [
        ("speedup", "Speedup over one worker", "Speedup (×)", "speedup.png"),
        ("efficiency_pct", "Parallel efficiency", "Efficiency (%)", "efficiency.png"),
        ("images_per_s", "Processing throughput", "Images per second", "throughput.png"),
    ]:
        plot_scaling(folder, batches, unit, footer, *spec)
    plot_categories(folder, groups[max(groups)], cfg, footer)
