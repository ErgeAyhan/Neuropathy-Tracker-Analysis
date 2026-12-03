import matplotlib.pyplot as plt
from pathlib import Path
from statistics import mean

from analyse import (
    participant_development,
    participant_labels,
    differences_by_day
)

OUTPUT_DIR = Path(__file__).resolve().parent / "results" / "grafer"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.linewidth": 0.9,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "legend.fontsize": 9,
    "pdf.fonttype": 42,
    "savefig.dpi": 300
})

fig, ax = plt.subplots(figsize=(8.5, 5.5))
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

colors = {
    "P05": "#009E73",
    "P09": "#E69F00",
    "P19": "#999933",
    "P20": "#AA4499"
}

# Udvikling pr. deltager
for participant_id, observations in sorted(participant_development.items()):

    observations = sorted(observations)
    days = [item[0] for item in observations]
    differences = [item[1] for item in observations]
    label = participant_labels[participant_id]

    ax.plot(
        days, differences,
        color=colors.get(label, "#0072B2"),
        marker="o",
        linewidth=1.4,
        markersize=5,
        label=label,
        zorder=3
    )

# Gennemsnit pr. testdag
observed_days = sorted(differences_by_day)
mean_differences = [
    mean(differences_by_day[day])
    for day in observed_days
]

ax.plot(
    observed_days, mean_differences,
    color="black",
    linestyle="--",
    marker="s",
    linewidth=1.5,
    markersize=5,
    label="Gennemsnit",
    zorder=4
)

# Akser og layout
ax.set_xlabel("Testdag", labelpad=8)
ax.set_ylabel("Absolut scoreforskel (point)", labelpad=8)

ax.set_xticks(observed_days)
ax.set_xticklabels([
    f"{day}\n(n={len(differences_by_day[day])})"
    for day in observed_days
])

ax.set_yticks(range(0, 5))

ax.set_xlim(min(observed_days) - 0.15, max(observed_days) + 0.15)
ax.set_ylim(-0.2, 4.5)
ax.grid(False)

for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_color("black")
    spine.set_linewidth(0.9)

ax.tick_params(
    axis="both",
    direction="out",
    length=4,
    width=0.8,
    pad=5,
    colors="black"
)

ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.22),
    ncol=5,
    frameon=False,
    handlelength=2.0,
    columnspacing=1.2,
    labelspacing=0.7
)

fig.tight_layout(pad=2.0)

# Gem figur
for extension in ["pdf", "png"]:
    fig.savefig(
        OUTPUT_DIR / f"udvikling.{extension}",
        dpi=300,
        bbox_inches="tight",
        pad_inches=0.3,
        facecolor="white"
    )

plt.show()