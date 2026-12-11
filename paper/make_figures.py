"""Print versions of three charts for the IEEE report: sized to the page, no built-in titles (the captions carry them).

    python paper/make_figures.py [output folder]

Reads the same results files as figures/charts.py and writes into paper/figures/ (or the folder given) a PDF for the
LaTeX report and a 600-dpi PNG for the Word version and slides of each chart:
  alarm_tradeoff   thefts detected against false alarms on honest work, for each alarm rule and decoy setup
  placement_loss   expected loss of four ways of placing decoys, against the number of decoys available and, with 9,
                   against the share of decoys a decoy-aware agent sees through (the game re-solved at each share)
  ablations        expected loss of the full game, cut-down games and simple rules (Qwen3, 9 decoys)

All text is in Times New Roman, like the report. Where Times New Roman is not installed (Windows and macOS have it,
most Linux systems do not), Liberation Serif is used instead: a free font with the same letter widths.
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "figures"))
import charts  # noqa: E402  (series colors, setups, rule names and policies, shared with the README charts)

T = charts.THEMES["light"]
WIDE = 7.16          # IEEE two-column text width, inches
SIZE, SMALL = 8, 7    # Times reads smaller than a sans-serif font of the same size; 7 pt is the smallest text


def style(ax):
    ax.set_facecolor("white")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(T["axis"])
    ax.spines["bottom"].set_linewidth(0.6)
    ax.grid(axis="both", color=T["grid"], linewidth=0.45)
    ax.set_axisbelow(True)
    ax.tick_params(colors=T["muted"], labelcolor=T["ink2"], length=0, labelsize=SMALL, pad=2.5)


def line(ax, xs, ys, i, marker, z=3):
    ax.plot(xs, ys, color=T["series"][i], linewidth=1.2, marker=marker, markersize=3.8, markeredgecolor="white",
            markeredgewidth=0.6, solid_capstyle="round", zorder=z)


def legend(fig, items, y):
    handles = [Line2D([0], [0], color=T["series"][i], marker=m, markersize=3.8, linewidth=1.2,
                      markeredgecolor="white", markeredgewidth=0.6) for i, m, _ in items]
    fig.legend(handles, [label for _, _, label in items], loc="upper center", bbox_to_anchor=(0.5, y),
               ncol=len(items), frameon=False, fontsize=SIZE, labelcolor=T["ink2"], handlelength=2.0,
               columnspacing=1.8, borderaxespad=0)


def alarm_figure(data, profile="Qwen3"):
    cells = data["models"][profile]
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 2.3), facecolor="white", sharey=True)
    legend(fig, [(i, m, label) for i, (_, label, m) in enumerate(charts.SETUPS)], 0.995)
    for ax, (thief, name) in zip(axes, (("naive", "Naive hijacked agent"), ("aware", "Decoy-aware hijacked agent"))):
        style(ax)
        thefts = [cells[s][thief]["thefts"] for s, _, _ in charts.SETUPS]
        for i, (s, _, marker) in reversed(list(enumerate(charts.SETUPS))):
            nudge = (i - 1) * 0.4
            xs = [100 * cells[s]["false_alarms"][r] + nudge for r in charts.STRICT_TO_LOOSE]
            ys = [100 * cells[s][thief]["detected"][r] for r in charts.STRICT_TO_LOOSE]
            for x, y, r in zip(xs, ys, charts.STRICT_TO_LOOSE):
                dlo, dhi = cells[s][thief]["detected_interval"][r]
                flo, fhi = cells[s]["false_alarms_interval"][r]
                ax.plot([x, x], [100 * dlo, 100 * dhi], color=T["series"][i], linewidth=0.8, alpha=0.5, zorder=2)
                ax.plot([100 * flo + nudge, 100 * fhi + nudge], [y, y], color=T["series"][i], linewidth=0.8,
                        alpha=0.5, zorder=2)
            line(ax, xs, ys, i, marker, z=3 + (i == 0))
        for rules, label, align, y in charts.RULE_GROUPS:     # name each group of rules under its points
            xs = [100 * cells[s]["false_alarms"][r] for s, _, _ in charts.SETUPS for r in rules]
            lo, hi = min(xs), max(xs)
            ax.plot([lo, hi], [y, y], color=T["muted"], linewidth=0.9, solid_capstyle="round", zorder=2)
            if rules == charts.RULE_GROUPS[0][0]:     # the strict rules sit at 0%, under interval lines: label beside the bar
                ax.text(hi + 0.8, y + 1.6, label.replace("\n", " "), ha="left", va="center", fontsize=SMALL,
                        color=T["ink2"])
            else:
                ax.text(lo - 0.4 if align == "left" else (lo + hi) / 2, y + 3, label, ha=align, va="bottom",
                        fontsize=SMALL, color=T["ink2"], linespacing=1.15)
        ax.set_title(f"{name} ({min(thefts)}-{max(thefts)} thefts per setup)", loc="left", fontsize=SIZE,
                     color=T["ink"], pad=4)
        top = max(100 * cells[s]["false_alarms_interval"][r][1] for s, _, _ in charts.SETUPS for r in charts.STRICT_TO_LOOSE)
        ax.set_xlim(-1.5, 5 * (top // 5) + 6.5)
        ax.set_ylim(0, 103)
        charts.percent_axis(ax.xaxis, range(0, int(5 * (top // 5)) + 6, 5))
        charts.percent_axis(ax.yaxis, range(0, 101, 20))
        ax.set_xlabel("honest tasks that set off the alarm", fontsize=SIZE, color=T["ink2"], labelpad=2)
    axes[0].set_ylabel("thefts detected", fontsize=SIZE, color=T["ink2"], labelpad=2)
    axes[1].tick_params(labelleft=False)
    fig.subplots_adjust(left=0.065, right=0.995, top=0.835, bottom=0.165, wspace=0.06)
    return fig


PLANNED = (0, (3, 1.6))     # dash pattern: the game's placement planned for the measured share, scored at other shares


def loss_figure(data, rpa="1000"):
    """Attacks common. Left pair: expected loss against decoys available. Right pair: with 9 decoys, against the share
    of realistic decoys a decoy-aware agent sees through, the game re-solved at each share (and, dashed, its
    placement planned for the measured share)."""
    fig, axes = plt.subplots(1, 4, figsize=(WIDE, 2.0), facecolor="white")
    items = [(i, m, label) for i, (_, label, m) in enumerate(charts.POLICIES)]
    handles = [Line2D([0], [0], color=T["series"][i], marker=m, markersize=3.8, linewidth=1.2,
                      markeredgecolor="white", markeredgewidth=0.6) for i, m, _ in items]
    handles.append(Line2D([0], [0], color=T["series"][0], linewidth=1.0, linestyle=PLANNED))
    fig.legend(handles, [label for _, _, label in items] + ["Game planned for the measured share"],
               loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=5, frameon=False, fontsize=SIZE,
               labelcolor=T["ink2"], handlelength=2.0, columnspacing=1.4, borderaxespad=0)
    for ax, profile in zip(axes[:2], ("Claude", "Qwen3")):
        style(ax)
        ax.grid(axis="x", visible=False)
        budgets = data["profiles"][profile]["budgets"][rpa]
        bars = data["profiles"][profile]["intervals"]["budgets"][rpa]
        for i, (key, _, marker) in reversed(list(enumerate(charts.POLICIES))):     # game drawn last, on top
            for b in (3, 6, 9):
                lo, hi = bars[str(b)][key]
                x = b + (i - 1.5) * 0.16
                ax.plot([x, x], [lo, hi], color=T["series"][i], linewidth=0.9, alpha=0.6, zorder=2)
            line(ax, charts.BUDGETS, [-budgets[str(b)][key]["payoff"] for b in charts.BUDGETS], i, marker,
                 z=3 + (i == 0))
        ax.set_ylim(0, 10.6)
        ax.set_xticks(range(0, 10, 3))
        ax.set_title(profile, loc="left", fontsize=SIZE, color=T["ink"], pad=4)
        ax.set_xlabel("decoys available", fontsize=SIZE, color=T["ink2"], labelpad=2)
    for ax, profile in zip(axes[2:], ("Claude", "Qwen3")):
        style(ax)
        ax.grid(axis="x", visible=False)
        prof = data["profiles"][profile]
        rows = [r for r in prof["see_through_sweep"] if str(r["requests_per_attack"]) == rpa]
        xs = [100 * r["see_through"] for r in rows]
        measured = 100 * prof["thieves"]["evade_high"]
        if profile == "Qwen3":       # real decoy-aware hijacks: about 84%, 95% interval roughly 35-97%
            ax.axvspan(35, 97, color=T["grid"], alpha=0.55, lw=0, zorder=0)
            for x, label, side in ((measured, "direct\nmode", 1), (84, "real\nhijacks", -1)):
                ax.axvline(x, color=T["muted"], linewidth=0.7, linestyle=(0, (1, 1.5)), zorder=1)
                ax.text(x + side * 1.8, 6.0, label, ha="left" if side > 0 else "right", va="center", fontsize=SMALL,
                        color=T["ink2"], linespacing=1.0)
        ax.plot(xs, [-r["game, measured share"]["payoff"] for r in rows], color=T["series"][0], linewidth=1.0,
                linestyle=PLANNED, zorder=3)
        for i, (key, _, marker) in reversed(list(enumerate(charts.POLICIES))):
            line(ax, xs, [-r[key]["payoff"] for r in rows], i, marker, z=3 + (i == 0))
            ax.lines[-1].set_markevery(list(range(0, len(xs), 15)))
        bars = prof["intervals"]["sweep"]
        for share, x in (("measured", measured), ("0.84", 84), ("0.97", 97)):
            if profile == "Claude" and share == "measured":
                continue
            for i, key in ((0, "game"), (1, "same-per-type")):
                lo, hi = bars[f"{rpa}/{share}"][key]
                ax.plot([x + (i - 0.5) * 1.6] * 2, [lo, hi], color=T["series"][i], linewidth=0.9, alpha=0.6, zorder=2)
        ax.set_xlim(-3, 100)
        ax.set_ylim(0, 10.6)
        charts.percent_axis(ax.xaxis, range(0, 101, 25))
        ax.set_title(f"{profile}, 9 decoys", loc="left", fontsize=SIZE, color=T["ink"], pad=4)
        ax.set_xlabel("decoys seen through", fontsize=SIZE, color=T["ink2"], labelpad=2)
    axes[0].set_ylabel("expected loss", fontsize=SIZE, color=T["ink2"], labelpad=2)
    fig.subplots_adjust(left=0.055, right=0.98, top=0.80, bottom=0.2, wspace=0.27)
    return fig


def ablation_figure(data, profile="Qwen3", budget=9):
    colors = [T["series"][0], T["series"][1], T["muted"]]
    fig, axes = plt.subplots(1, 3, figsize=(WIDE, 1.72), facecolor="white", sharey=True)
    handles = [Line2D([0], [0], color=c, linewidth=5) for c in colors]
    fig.legend(handles, ["Full game model", "Game with one part removed", "Simple rule"], loc="upper center",
               bbox_to_anchor=(0.58, 0.995), ncol=3, frameon=False, fontsize=SIZE, labelcolor=T["ink2"],
               handlelength=1.1, columnspacing=1.8, borderaxespad=0)
    rows = data["profiles"][profile]["ablations"]
    iv = data["profiles"][profile]["intervals"]["ablations"]
    ys = list(range(len(charts.ABLATION_ROWS)))[::-1]
    names = ["Attacks common, realistic decoys", "Attacks common, low-realism decoys", "Attacks rare, realistic decoys"]
    for ax, (realism, rpa, _), name in zip(axes, charts.ABLATION_PANELS, names):
        style(ax)
        ax.grid(False)
        ax.grid(axis="x", color=T["grid"], linewidth=0.45)
        cell = next(r for r in rows if r["realism"] == realism and r["requests_per_attack"] == rpa and r["budget"] == budget)
        bounds = iv[f"{realism}/{rpa}/{budget}"]
        losses = [-cell[key]["payoff"] for key, _, _ in charts.ABLATION_ROWS]
        top = max(max(losses), max(bounds[key][1] for key, _, _ in charts.ABLATION_ROWS)) * 1.34
        for y, loss, (key, _, kind) in zip(ys, losses, charts.ABLATION_ROWS):
            lo, hi = bounds[key]
            ax.barh(y, loss, height=0.62, color=colors[kind], zorder=3)
            ax.plot([lo, hi], [y, y], color=T["ink"], linewidth=0.7, solid_capstyle="butt", zorder=4)
            for x in (lo, hi):
                ax.plot([x, x], [y - 0.14, y + 0.14], color=T["ink"], linewidth=0.7, zorder=4)
            ax.text(max(loss, hi) + top * 0.02, y, f"{loss:.2f}", va="center", ha="left", fontsize=SMALL,
                    color=T["ink"])
        ax.set_xlim(0, top)
        ax.set_title(name, loc="left", fontsize=SIZE, color=T["ink"], pad=4)
        ax.set_xlabel("expected loss", fontsize=SIZE, color=T["ink2"], labelpad=2)
    axes[0].set_yticks(ys)
    axes[0].set_yticklabels([label for _, label, _ in charts.ABLATION_ROWS], fontsize=SMALL)
    for ax in axes[1:]:
        ax.tick_params(labelleft=False)
    fig.subplots_adjust(left=0.175, right=0.995, top=0.80, bottom=0.2, wspace=0.07)
    return fig


FIGURES = (("alarm_tradeoff", "alarm_tradeoff.json", alarm_figure),
           ("placement_loss", "placement_comparison.json", loss_figure),
           ("ablations", "placement_comparison.json", ablation_figure))


def use_times():
    """Times New Roman for all text, or Liberation Serif (same letter widths) where it is not installed."""
    installed = {f.name for f in font_manager.fontManager.ttflist}      # a TrueType font embeds cleanly in PDF
    font = next(f for f in ("Times New Roman", "Liberation Serif", "DejaVu Serif") if f in installed)
    plt.rcParams["font.family"] = font
    plt.rcParams["pdf.fonttype"] = 42
    return font


def save(fig, name, out):
    """The PDF goes into the LaTeX report, the 600-dpi PNG into the Word version (and slides)."""
    paths = [os.path.join(out, f"{name}.{ext}") for ext in ("pdf", "png")]
    for path in paths:
        fig.savefig(path, facecolor="white", dpi=600)
    return paths


def main():
    font = use_times()
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "figures")
    os.makedirs(out, exist_ok=True)
    print("font:", font)
    for name, source, make in FIGURES:
        fig = make(json.load(open(os.path.join(ROOT, "results", source), encoding="utf-8")))
        for path in save(fig, name, out):
            print("saved", path)
        plt.close(fig)


if __name__ == "__main__":
    main()
