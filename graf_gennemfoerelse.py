import matplotlib.pyplot as plt
from pathlib import Path

from analyse import (
    final_records,
    started_deployments,
    participant_labels,
    parse_time,
    export_time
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

colors = [
    "#0072B2", "#D55E00", "#009E73",
    "#CC79A7", "#56B4E9", "#E69F00",
    "#882255", "#44AA99", "#332288",
    "#999933", "#AA4499"
]

color_index = 0
zero_followups = []

# Gennemførelse pr. deltager
for participant_id, label in participant_labels.items():

    start = parse_time(started_deployments[participant_id])
    observed_days = min(
        21, (export_time - start).total_seconds() / 86400
    )

    if observed_days < 0:
        continue

    examination_days = []

    for record in final_records:
        if record["studyDeploymentId"] == participant_id:
            completed = parse_time(
                record["measurement"]["data"]["completedAt"]
            )
            day = (completed - start).total_seconds() / 86400

            if 0 <= day <= observed_days:
                examination_days.append(day)

    if not examination_days:
        zero_followups.append(observed_days)
        continue

    x = [0]
    y = [0]

    for day in [7, 14, 21]:
        if day <= observed_days:
            x.append(day)
            y.append(sum(d <= day for d in examination_days))

    if observed_days > x[-1]:
        x.append(observed_days)
        y.append(len(examination_days))

    ax.plot(
        x, y,
        color=colors[color_index % len(colors)],
        linewidth=1.4,
        marker="o",
        markersize=4,
        label=label,
        zorder=3
    )

    color_index += 1

# Deltagere uden undersøgelser
if zero_followups:
    ax.plot(
        [0, max(zero_followups)], [0, 0],
        color="#999999",
        linewidth=1.5,
        label=f"Ingen undersøgelser (n={len(zero_followups)})",
        zorder=2
    )

# Planlagte ugemål
ax.plot(
    [0, 7, 14, 21], [0, 6, 12, 18],
    color="black",
    linestyle="--",
    linewidth=1.5,
    marker="o",
    markersize=4,
    label="Planlagte ugemål",
    zorder=4
)

# Akser og layout
ax.set_xticks([0, 7, 14, 21])
ax.set_xticklabels(["Start", "Uge 1", "Uge 2", "Uge 3"])
ax.set_yticks([0, 3, 6, 9, 12, 15, 18])

ax.set_xlabel("Tid siden deltagerens studiestart", labelpad=8)
ax.set_ylabel(
    "Samlet antal gennemførte selvundersøgelser",
    labelpad=8
)

ax.set_xlim(-0.4, 21.4)
ax.set_ylim(-0.5, 19)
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
    ncol=4,
    frameon=False,
    handlelength=2.0,
    columnspacing=1.2,
    labelspacing=0.7
)

fig.tight_layout(pad=2.0)

# Gem figur
for extension in ["pdf", "png"]:
    fig.savefig(
        OUTPUT_DIR / f"gennemfoerelse_professionel.{extension}",
        dpi=300,
        bbox_inches="tight",
        pad_inches=0.3,
        facecolor="white"
    )

plt.show()