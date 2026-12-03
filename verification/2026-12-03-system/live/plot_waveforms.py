from pathlib import Path
import argparse
import csv
import json
import os
import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt, font_manager

parser = argparse.ArgumentParser(description="Plot exported MB0.5 simulation traces.")
parser.add_argument(
    "data", type=Path, help="Directory containing summary.json and the CSVs"
)
args = parser.parse_args()
out = args.data
font = os.environ.get("CJK_FONT", "/Library/Fonts/Arial Unicode.ttf")
font_manager.fontManager.addfont(font)
plt.rcParams.update(
    {
        "font.family": font_manager.FontProperties(fname=font).get_name(),
        "font.size": 10,
        "axes.unicode_minus": False,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.edgecolor": "#aebaba",
        "axes.labelcolor": "#25484b",
        "text.color": "#183b3d",
        "xtick.color": "#416065",
        "ytick.color": "#416065",
    }
)
teal = "#087869"
copper = "#b95119"
blue = "#3d64a8"
fig, axes = plt.subplots(3, 1, figsize=(10.5, 8.7), layout=None)
fig.subplots_adjust(hspace=0.90, top=0.845, bottom=0.105, left=0.11, right=0.965)


def values(file):
    with (out / file).open() as stream:
        reader = csv.DictReader(stream)
        columns = {name: [] for name in reader.fieldnames}
        for row in reader:
            for name, value in row.items():
                columns[name].append(float(value))
        return columns


def label(ax, title, xmax):
    ax.set_title(title, loc="left", fontweight="bold", fontsize=12, pad=9)
    ax.set_xlim(0, xmax)
    ax.set_xlabel("模型时间 (ms)", fontsize=9, labelpad=3)
    ax.grid(axis="y", linewidth=0.55, color="#dce5e5")


def leg(ax):
    ax.legend(
        loc="upper right",
        ncol=3,
        frameon=False,
        fontsize=9,
        handlelength=1.7,
        columnspacing=1.25,
    )


u = values("usb-override.csv")
x = [1000 * t for t in u["time_s"]]
ax = axes[0]
ax.plot(x, u["BAT_RAW_V"], color=teal, lw=2, label="动力供电前级 BAT_RAW")
ax.plot(x, u["USB_V"], color=blue, lw=1.5, ls="--", label="Type-C 输入 VBUS")
ax.set_ylim(-0.35, 10.0)
ax.set_yticks([0, 2, 4, 6, 8])
ax.set_ylabel("电压 (V)")
label(ax, "USB 热插拔   /   运行开关保持闭合时，插入充电线会关断 BAT_RAW", 70)
leg(ax)
ax.annotate(
    "27 ms  ·  0.000249 V",
    xy=(27, 0.000249),
    xytext=(29, 2.5),
    fontsize=9,
    color=teal,
    arrowprops={"arrowstyle": "-", "color": teal},
)
ax = axes[1]
for name, c, n in [
    ("stiff", teal, "7.4 V / 0.15 Ω / 1.25 A"),
    ("mid", blue, "7.4 V / 0.35 Ω / 2 A"),
    ("soft", copper, "6.6 V / 0.60 Ω / 2 A"),
]:
    s = values(name + ".csv")
    ax.plot([1000 * t for t in s["t_s"]], s["ACT_V_V"], color=c, lw=1.8, label=n)
ax.axhline(5.48, color="#303b3e", ls=":", lw=1)
ax.text(13.7, 5.52, "门限 5.48 V", ha="right", fontsize=9)
ax.set_ylim(4.8, 8.3)
ax.set_yticks([5, 6, 7, 8])
ax.set_ylabel("舵机轨 ACT_V (V)")
label(ax, "舵机负载阶跃   /   三种供电条件中，软电源低至 5.160 V", max(s["t_s"]) * 1000)
leg(ax)
ax = axes[2]
a = values("arm-timeout.csv")
ax.step(a["time_ms"], a["permitted"], where="post", lw=2, color=teal)
ax.axvline(70, color=blue, ls="--", lw=1)
ax.axvline(321, color=copper, ls="--", lw=1)
ax.text(74, 0.50, "70 ms\n最后有效遥控帧", color=blue, fontsize=9)
ax.text(317, 0.49, "321 ms\n输出许可撤销", ha="right", color=copper, fontsize=9)
ax.set_ylim(-0.16, 1.28)
ax.set_yticks([0, 1], ["关", "开"])
ax.set_ylabel("PWM 许可")
label(ax, "主控失联保护   /   真实 ARM 指令在模拟外设环境执行", 354)
fig.text(
    0.11,
    0.950,
    "蝴蝶主板  |  本次运行波形",
    fontsize=22,
    fontweight="bold",
    color="#154e4c",
)
d = json.loads((out / "summary.json").read_text())
fig.text(
    0.11,
    0.910,
    "MB0.5 六层台架板    ·    仿真记录    ·    "
    + d["run_at"][:19].replace("T", "  ")
    + "（北京时间）",
    fontsize=11,
    color="#476869",
)
fig.text(
    0.11,
    0.036,
    "前两图为 ngspice 瞬态模型，第三图为编译后固件的指令回放。各图时间轴独立；实物采样数为 0。",
    fontsize=9,
    color="#56716f",
)
fig.savefig(out / "本次运行波形.png", dpi=155, bbox_inches="tight", pad_inches=0.3)
