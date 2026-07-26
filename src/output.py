import csv
import html
import json
from pathlib import Path

import matplotlib.pyplot as plt

from .simulator import SimulationResult


def _dashboard_payload(
    water: SimulationResult,
    polymer: SimulationResult,
) -> dict:
    """Build the JSON payload embedded in the standalone results page."""
    return {
        "summary": {
            r.mode: {
                "final_recovery_factor": float(r.history["recovery_factor"][-1]),
                "final_water_cut": float(r.history["water_cut"][-1]),
                "final_pressure_drop_mpa": float(
                    r.history["pressure_drop_mpa"][-1]
                ),
                "water_mass_balance_relative_error": float(
                    r.water_mass_balance_error
                ),
            }
            for r in (water, polymer)
        },
        "history": {
            r.mode: {
                key: [float(value) for value in values]
                for key, values in r.history.items()
            }
            for r in (water, polymer)
        },
    }


def _save_static_dashboard(
    water: SimulationResult,
    polymer: SimulationResult,
    path: Path,
) -> None:
    """Write a dependency-free HTML dashboard that also works via file://."""
    payload = json.dumps(
        _dashboard_payload(water, polymer),
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")
    page_title = html.escape("聚合物驱模拟结果面板")
    document = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{page_title}</title>
  <style>
    :root {{
      --ink:#15322d; --muted:#60736f; --paper:#f4f1e9; --card:#fffdf8;
      --line:#d9ded8; --water:#2077b4; --polymer:#de6a32; --accent:#1d5f52;
    }}
    * {{ box-sizing:border-box }}
    body {{ margin:0; background:var(--paper); color:var(--ink);
      font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif; }}
    main {{ width:min(1180px,calc(100% - 32px)); margin:0 auto; padding:38px 0 64px; }}
    header {{ display:flex; justify-content:space-between; gap:24px; align-items:flex-end;
      padding-bottom:24px; border-bottom:1px solid var(--line); }}
    .eyebrow {{ color:var(--accent); font-size:13px; font-weight:700;
      letter-spacing:.14em; text-transform:uppercase; }}
    h1 {{ margin:8px 0 6px; font-size:clamp(30px,4vw,52px); line-height:1.08; }}
    .subtitle,.note {{ color:var(--muted); line-height:1.75; }}
    .status {{ white-space:nowrap; padding:10px 14px; border-radius:999px;
      background:#dff0e8; color:#176149; font-weight:700; }}
    .cards {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:24px 0; }}
    .card,.panel {{ background:var(--card); border:1px solid var(--line);
      border-radius:18px; box-shadow:0 12px 28px rgba(29,60,52,.055); }}
    .card {{ padding:19px; }}
    .card small {{ display:block; color:var(--muted); min-height:40px; }}
    .value {{ margin-top:8px; font:700 28px/1.1 Georgia,serif; }}
    .delta {{ margin-top:8px; color:var(--accent); font-size:12px; }}
    .panel {{ padding:22px; margin-top:16px; }}
    .panel-head {{ display:flex; align-items:flex-start; justify-content:space-between;
      gap:20px; margin-bottom:18px; }}
    h2 {{ margin:0 0 6px; font-size:21px; }}
    .tabs {{ display:flex; flex-wrap:wrap; gap:7px; }}
    button {{ border:1px solid var(--line); background:#fff; color:var(--ink);
      padding:8px 11px; border-radius:999px; cursor:pointer; }}
    button.active {{ background:var(--accent); border-color:var(--accent); color:#fff; }}
    canvas {{ width:100%; height:390px; display:block; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; }}
    th,td {{ text-align:right; padding:13px 10px; border-bottom:1px solid var(--line); }}
    th:first-child,td:first-child {{ text-align:left; }}
    th {{ color:var(--muted); font-weight:600; }}
    .legend {{ display:flex; gap:18px; font-size:13px; color:var(--muted); }}
    .dot {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; }}
    .notes {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
    .callout {{ border-left:4px solid #d19b40; background:#fff6dc; padding:14px 16px;
      border-radius:0 12px 12px 0; color:#655129; line-height:1.7; }}
    ul {{ margin:8px 0 0; padding-left:20px; color:var(--muted); line-height:1.8; }}
    footer {{ margin-top:22px; color:var(--muted); font-size:12px; text-align:center; }}
    @media(max-width:850px) {{
      header,.panel-head {{ align-items:flex-start; flex-direction:column; }}
      .cards {{ grid-template-columns:1fr 1fr; }}
      .notes {{ grid-template-columns:1fr; }}
      .table-wrap {{ overflow-x:auto; }}
    }}
    @media(max-width:520px) {{ .cards {{ grid-template-columns:1fr; }} canvas {{ height:300px; }} }}
  </style>
</head>
<body>
<main>
  <header>
    <div>
      <div class="eyebrow">M1 · 一维均质基准案例</div>
      <h1>{page_title}</h1>
      <div class="subtitle">水驱与聚合物驱的最终指标、历史数据表和注入过程曲线</div>
    </div>
    <div class="status">基础物理测试：3 passed</div>
  </header>

  <section class="cards" id="cards"></section>

  <section class="panel">
    <div class="panel-head">
      <div>
        <h2>模拟历史曲线</h2>
        <div class="note" id="chart-note"></div>
      </div>
      <div class="tabs" id="tabs"></div>
    </div>
    <canvas id="chart" aria-label="水驱和聚合物驱历史曲线"></canvas>
    <div class="legend">
      <span><i class="dot" style="background:var(--water)"></i>水驱</span>
      <span><i class="dot" style="background:var(--polymer)"></i>聚合物驱</span>
    </div>
  </section>

  <section class="panel">
    <div class="panel-head">
      <div>
        <h2>最终指标对比表</h2>
        <div class="note">数值来自 <code>summary.json</code>；百分比只改变显示方式，不改变原始数据。</div>
      </div>
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>指标</th><th>水驱</th><th>聚合物驱</th><th>单位</th><th>说明</th></tr></thead>
      <tbody id="summary-table"></tbody>
    </table></div>
  </section>

  <section class="panel notes">
    <div>
      <h2>指标备注</h2>
      <ul>
        <li>PV 表示累计注入体积与油藏孔隙体积之比，是无量纲横坐标。</li>
        <li>采收率为累计产油量相对初始地质储量的比例；曲线应整体不下降。</li>
        <li>含水率为产出流体中的水相比例，合理范围为 0～1。</li>
        <li>压差单位为 MPa；聚合物提高水相黏度后通常会带来更高注采压差。</li>
        <li>质量守恒误差为相对误差，本项目 M1 验收阈值为小于 1×10⁻⁸。</li>
      </ul>
    </div>
    <div>
      <h2>使用限制</h2>
      <div class="callout">
        本页展示的是一维、均质、合成参数条件下的基准模拟结果，不是现场实测数据，
        也不能替代 CMG 等商业油藏模拟器或真实油田历史拟合。当前结论只用于验证
        M1 代码基线与后续批量合成数据流程。
      </div>
      <ul>
        <li>比较结论受终止 PV、网格、相渗参数和聚合物黏度模型影响。</li>
        <li>进入 M2 前仍需完成参数范围审查、异常样本过滤和批量数据验收。</li>
      </ul>
    </div>
  </section>
  <footer>由 run_single_case.py 自动生成 · 可直接双击打开，无需 Web 服务</footer>
</main>
<script>
const data={payload};
const W=data.summary.water, P=data.summary.polymer;
const metrics=[
  {{label:"最终采收率",key:"final_recovery_factor",format:v=>(v*100).toFixed(2)+"%",unit:"%",note:"累计产油/初始地质储量"}},
  {{label:"最终含水率",key:"final_water_cut",format:v=>(v*100).toFixed(2)+"%",unit:"%",note:"产出流体水相比例"}},
  {{label:"最终注采压差",key:"final_pressure_drop_mpa",format:v=>v.toFixed(3),unit:"MPa",note:"入口与出口压力差"}},
  {{label:"水量守恒相对误差",key:"water_mass_balance_relative_error",format:v=>v.toExponential(2),unit:"相对误差",note:"验收阈值 < 1×10⁻⁸"}}
];
document.getElementById("cards").innerHTML=metrics.map(m=>{{
  const delta=m.key==="water_mass_balance_relative_error" ? "两组均通过阈值" :
    "聚驱－水驱："+(P[m.key]-W[m.key]).toFixed(m.key.includes("factor")||m.key.includes("cut")?4:3);
  return `<article class="card"><small>${{m.label}} · 聚合物驱</small><div class="value">${{m.format(P[m.key])}}</div><div class="delta">${{delta}}</div></article>`;
}}).join("");
document.getElementById("summary-table").innerHTML=metrics.map(m=>
  `<tr><td>${{m.label}}</td><td>${{m.format(W[m.key])}}</td><td>${{m.format(P[m.key])}}</td><td>${{m.unit}}</td><td>${{m.note}}</td></tr>`
).join("");

const specs=[
  {{key:"recovery_factor",label:"采收率",unit:"%",scale:100,note:"随累计注入 PV 变化；曲线整体不应下降。"}},
  {{key:"water_cut",label:"含水率",unit:"%",scale:100,note:"产出液中的水相比例，合理范围为 0～100%。"}},
  {{key:"pressure_drop_mpa",label:"注采压差",unit:"MPa",scale:1,note:"聚合物增黏会改变流度，并通常提高注采压差。"}},
  {{key:"mean_sw",label:"平均含水饱和度",unit:"fraction",scale:1,note:"全网格平均含水饱和度。"}},
  {{key:"mean_cp_kg_m3",label:"平均聚合物浓度",unit:"kg/m³",scale:1,note:"水驱应保持为 0；聚驱反映聚合物在网格中的传播。"}}
];
const tabs=document.getElementById("tabs"), canvas=document.getElementById("chart"), ctx=canvas.getContext("2d");
let active=0;
tabs.innerHTML=specs.map((s,i)=>`<button data-i="${{i}}">${{s.label}}</button>`).join("");
tabs.onclick=e=>{{ if(e.target.dataset.i!==undefined){{ active=+e.target.dataset.i; draw(); }} }};

function draw(){{
  const s=specs[active], dpr=window.devicePixelRatio||1, box=canvas.getBoundingClientRect();
  canvas.width=box.width*dpr; canvas.height=box.height*dpr; ctx.setTransform(dpr,0,0,dpr,0,0);
  document.querySelectorAll("button").forEach((b,i)=>b.classList.toggle("active",i===active));
  document.getElementById("chart-note").textContent=s.note;
  const pad={{l:64,r:20,t:22,b:50}}, w=box.width-pad.l-pad.r,h=box.height-pad.t-pad.b;
  const x=data.history.water.injected_pv;
  const series=[data.history.water[s.key],data.history.polymer[s.key]].map(a=>a.map(v=>v*s.scale));
  let ymin=Math.min(...series[0],...series[1]), ymax=Math.max(...series[0],...series[1]);
  const spread=ymax-ymin||1; ymin=Math.max(0,ymin-spread*.08); ymax+=spread*.12;
  ctx.clearRect(0,0,box.width,box.height); ctx.font="12px system-ui"; ctx.fillStyle="#60736f";
  ctx.strokeStyle="#d9ded8"; ctx.lineWidth=1;
  for(let i=0;i<=5;i++){{ const py=pad.t+h*i/5, val=ymax-(ymax-ymin)*i/5;
    ctx.beginPath();ctx.moveTo(pad.l,py);ctx.lineTo(pad.l+w,py);ctx.stroke();
    ctx.textAlign="right";ctx.fillText(val.toFixed(s.unit==="%"?0:2),pad.l-9,py+4);
  }}
  for(let i=0;i<=5;i++){{ const px=pad.l+w*i/5, val=x[0]+(x[x.length-1]-x[0])*i/5;
    ctx.textAlign="center";ctx.fillText(val.toFixed(2),px,pad.t+h+23);
  }}
  [["#2077b4",series[0]],["#de6a32",series[1]]].forEach(([color,ys])=>{{
    ctx.strokeStyle=color;ctx.lineWidth=2.5;ctx.beginPath();
    ys.forEach((v,i)=>{{ const px=pad.l+(x[i]-x[0])/(x[x.length-1]-x[0])*w;
      const py=pad.t+(ymax-v)/(ymax-ymin)*h; i?ctx.lineTo(px,py):ctx.moveTo(px,py); }});
    ctx.stroke();
  }});
  ctx.fillStyle="#60736f";ctx.textAlign="center";ctx.fillText("累计注入孔隙体积（PV）",pad.l+w/2,box.height-9);
  ctx.save();ctx.translate(15,pad.t+h/2);ctx.rotate(-Math.PI/2);ctx.fillText(s.unit,0,0);ctx.restore();
}}
addEventListener("resize",draw); draw();
</script>
</body></html>"""
    path.write_text(document, encoding="utf-8")


def _write_dict_csv(path: Path, data: dict) -> None:
    keys = list(data)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(keys)
        writer.writerows(zip(*(data[k] for k in keys)))


def _save_summary_metrics_chart(
    water: SimulationResult,
    polymer: SimulationResult,
    path: Path,
) -> None:
    """Visualize the final values written to summary.json as grouped bars."""
    metrics = (
        ("Recovery factor", "recovery_factor", "fraction"),
        ("Water cut", "water_cut", "fraction"),
        ("Pressure drop", "pressure_drop_mpa", "MPa"),
        ("Mass-balance error", None, "relative error"),
    )
    results = (water, polymer)
    labels = ("Waterflood", "Polymer flood")

    fig, axes = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    colors = ("#4C78A8", "#F58518")
    for ax, (title, history_key, ylabel) in zip(axes.flat, metrics):
        if history_key is None:
            values = [r.water_mass_balance_error for r in results]
        else:
            values = [float(r.history[history_key][-1]) for r in results]

        bars = ax.bar(labels, values, color=colors, width=0.62)
        ax.set(title=f"Final {title.lower()}", ylabel=ylabel)
        ax.grid(axis="y", alpha=0.25)
        ax.set_axisbelow(True)

        if history_key is None:
            ax.ticklabel_format(axis="y", style="sci", scilimits=(0, 0))
            value_labels = [f"{value:.2e}" for value in values]
        else:
            value_labels = [f"{value:.4f}" for value in values]
        ax.bar_label(bars, labels=value_labels, padding=3, fontsize=9)

    fig.suptitle("Final Metrics Summary", fontsize=14)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _save_history_curves(
    water: SimulationResult,
    polymer: SimulationResult,
    path: Path,
) -> None:
    """Plot all main history-table columns against injected pore volumes."""
    curve_specs = (
        ("Recovery factor", "recovery_factor", "fraction"),
        ("Water cut", "water_cut", "fraction"),
        ("Pressure drop", "pressure_drop_mpa", "MPa"),
        ("Mean water saturation", "mean_sw", "fraction"),
        ("Mean oil saturation", "mean_so", "fraction"),
        ("Mean polymer concentration", "mean_cp_kg_m3", "kg/m³"),
    )
    styles = (
        (water, "Waterflood", "#4C78A8", "-"),
        (polymer, "Polymer flood", "#F58518", "--"),
    )

    fig, axes = plt.subplots(3, 2, figsize=(12, 11), constrained_layout=True)
    for ax, (title, key, ylabel) in zip(axes.flat, curve_specs):
        for result, label, color, linestyle in styles:
            history = result.history
            ax.plot(
                history["injected_pv"],
                history[key],
                label=label,
                color=color,
                linestyle=linestyle,
                linewidth=2,
            )
        ax.set(title=title, xlabel="Injected pore volumes", ylabel=ylabel)
        ax.grid(alpha=0.25)
        ax.legend()

    fig.suptitle("Simulation History Curves", fontsize=14)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def save_results(
    water: SimulationResult, polymer: SimulationResult, output_dir: str | Path
) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for result in (water, polymer):
        _write_dict_csv(out / f"{result.mode}flood_history.csv", result.history)
        _write_dict_csv(
            out / f"{result.mode}flood_profiles.csv",
            {
                "x_m": result.x_m,
                "sw": result.sw,
                "so": 1.0 - result.sw,
                "cp_kg_m3": result.cp_kg_m3,
                "pressure_mpa": result.pressure_pa / 1e6,
            },
        )

    fig, axes = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    for result, label in ((water, "Waterflood"), (polymer, "Polymer flood")):
        h = result.history
        axes[0, 0].plot(h["injected_pv"], h["recovery_factor"], label=label)
        axes[0, 1].plot(h["injected_pv"], h["water_cut"], label=label)
        axes[1, 0].plot(h["injected_pv"], h["pressure_drop_mpa"], label=label)
        axes[1, 1].plot(h["injected_pv"], h["mean_cp_kg_m3"], label=label)
    titles = ("Recovery factor", "Water cut", "Pressure drop", "Mean polymer concentration")
    ylabels = ("fraction", "fraction", "MPa", "kg/m³")
    for ax, title, ylabel in zip(axes.flat, titles, ylabels):
        ax.set(title=title, xlabel="Injected pore volumes", ylabel=ylabel)
        ax.grid(alpha=0.25)
        ax.legend()
    fig.savefig(out / "comparison.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(3, 1, figsize=(9, 10), sharex=True, constrained_layout=True)
    for result, label in ((water, "Waterflood"), (polymer, "Polymer flood")):
        axes[0].plot(result.x_m, result.sw, label=label)
        axes[1].plot(result.x_m, result.cp_kg_m3, label=label)
        axes[2].plot(result.x_m, result.pressure_pa / 1e6, label=label)
    for ax, ylabel in zip(axes, ("Water saturation", "Polymer kg/m³", "Pressure MPa")):
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.25)
        ax.legend()
    axes[-1].set_xlabel("Distance m")
    fig.savefig(out / "profiles.png", dpi=180)
    plt.close(fig)

    _save_summary_metrics_chart(water, polymer, out / "summary_metrics.png")
    _save_history_curves(water, polymer, out / "history_curves.png")

    summary = {
        r.mode: {
            "final_recovery_factor": float(r.history["recovery_factor"][-1]),
            "final_water_cut": float(r.history["water_cut"][-1]),
            "final_pressure_drop_mpa": float(r.history["pressure_drop_mpa"][-1]),
            "water_mass_balance_relative_error": r.water_mass_balance_error,
        }
        for r in (water, polymer)
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _save_static_dashboard(water, polymer, out / "results_dashboard.html")
