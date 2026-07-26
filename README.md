# Polymer Flooding Synthetic Dataset — M1

本项目用于从零复现论文：

> *Enhancing Oil Recovery Predictions by Leveraging Polymer Flooding Simulations and Machine Learning Models on a Large-Scale Synthetic Dataset*

当前版本为第一阶段 **M1：单案例物理模拟**。本阶段先建立一个可独立运行的一维聚合物驱数值模拟器，对比水驱和聚合物驱的采收率、含水率、注采压差及空间分布，为后续批量生成合成数据集和训练机器学习模型打基础。

> 说明：论文没有完整公开原始数据集、模拟代码和全部数值细节。本项目属于方法复现，不保证结果与论文数据逐行一致。

---

## 1. 当前实现内容

- 一维、均质、不可压缩油水两相流模型
- Corey 型油水相对渗透率
- 聚合物浓度—水相黏度关系
- 油相、水相和总流度计算
- 水相分流量计算
- 一维压力分布计算
- 守恒型有限体积饱和度输运
- 聚合物随水相的对流输运
- CFL 条件控制的显式输运时间步
- 水驱和聚合物驱单案例对照
- 采收率、含水率和注采压差计算
- 水量质量守恒误差诊断
- CSV、JSON 和 PNG 结果输出
- 最终指标分组柱状图
- 历史表格关键字段可视化曲线
- 基础物理规律自动化测试

---

## 2. 项目结构

```text
polymer-flooding-reproduction/
├── config/
│   └── reservoir.yaml
├── outputs/
│   ├── comparison.png
│   ├── history_curves.png
│   ├── profiles.png
│   ├── summary_metrics.png
│   ├── summary.json
│   ├── waterflood_history.csv
│   ├── waterflood_profiles.csv
│   ├── polymerflood_history.csv
│   └── polymerflood_profiles.csv
├── polymer_sim/
│   ├── __init__.py
│   ├── config.py
│   ├── output.py
│   ├── physics.py
│   └── simulator.py
├── tests/
│   └── test_physics.py
├── README.md
├── requirements.txt
└── run_single_case.py
```

运行程序后还可能出现 `__pycache__/` 和 `.pytest_cache/`。它们是 Python 和 pytest 自动生成的缓存，不属于项目源码，可以删除。

---

## 3. 每个目录和文件的作用

### 3.1 `config/`：模拟参数

#### `config/reservoir.yaml`

单案例模拟的参数配置文件。油藏、流体、相对渗透率、聚合物和运行参数都集中写在这里。

主要参数分组如下：

| 分组 | 作用 | 主要参数 |
|---|---|---|
| `grid` | 定义一维油藏和网格 | 长度、横截面积、网格数 |
| `rock` | 定义岩石性质 | 孔隙度、绝对渗透率 |
| `fluid` | 定义基础流体性质 | 水黏度、油黏度 |
| `relative_permeability` | 定义 Corey 相渗曲线 | 束缚水、残余油、端点相渗、Corey 指数 |
| `polymer` | 定义聚合物体系 | 注入浓度、黏度关系系数 |
| `operation` | 定义注采和数值参数 | 注入速度、出口压力、终止 PV、CFL、输出点数 |

修改模拟工况时，优先修改这个文件，不要把参数直接写死在 `simulator.py` 中。

---

### 3.2 `polymer_sim/`：模拟器源代码

#### `polymer_sim/__init__.py`

Python 包入口，统一导出项目常用的类和函数，使入口程序可以写成：

```python
from polymer_sim import load_config, run_simulation
```

它本身不执行模拟，主要负责组织模块的对外接口。

#### `polymer_sim/config.py`

配置读取与参数管理模块，负责：

- 读取 `config/reservoir.yaml`
- 将 YAML 数据转换为 `SimulationConfig` 配置对象
- 将不同分组中的参数转换为统一属性
- 计算模拟器需要的派生参数
- 对配置值进行基础检查

程序中的其他模块通过配置对象获取参数，不需要直接解析 YAML。

#### `polymer_sim/physics.py`

基础物理公式模块，负责计算：

- 有效含水饱和度
- Corey 型水相相对渗透率
- Corey 型油相相对渗透率
- 聚合物溶液黏度
- 油相流度
- 水相流度
- 总流度
- 水相分流量

该模块只处理物理关系，不负责时间推进、文件读取或结果输出。

#### `polymer_sim/simulator.py`

M1 的核心数值模拟模块，负责：

- 建立一维有限体积网格
- 初始化含水饱和度、聚合物浓度和压力
- 根据当前状态计算流度
- 求解一维压力分布
- 计算单元界面通量
- 根据 CFL 条件确定输运时间步
- 更新含水饱和度
- 更新聚合物质量和浓度
- 分别处理水驱和聚合物驱边界条件
- 计算采收率、含水率和注采压差
- 记录模拟历史和最终空间剖面
- 计算水量质量守恒相对误差

`run_simulation(cfg, polymer=False)` 运行水驱，  
`run_simulation(cfg, polymer=True)` 运行聚合物驱。

#### `polymer_sim/output.py`

结果保存和绘图模块，负责：

- 自动创建 `outputs/` 目录
- 保存水驱和聚合物驱历史 CSV
- 保存最终空间剖面 CSV
- 绘制生产指标对比图
- 绘制最终空间剖面图
- 生成最终结果汇总 JSON

该模块不重新计算模拟结果，只把 `simulator.py` 返回的数据整理成文件。

---

### 3.3 `tests/`：自动化测试

#### `tests/test_physics.py`

基础物理和数值检查，包括：

1. 聚合物浓度增加时，水相黏度是否增加；
2. 水相分流量是否始终位于 0～1；
3. 水相分流量是否随含水饱和度总体增加；
4. 含水饱和度是否保持在物理边界内；
5. 最终采收率是否位于 0～1；
6. 采收率是否随注入过程单调不减；
7. 水量质量守恒误差是否低于设定阈值；
8. 当前参数下聚合物驱压差是否高于水驱。

测试通过只代表程序满足当前定义的基础检查，不代表已经达到商业油藏模拟器精度。

---

### 3.4 `outputs/`：运行结果

该目录中的文件由程序自动生成，可以删除。再次执行 `run_single_case.py` 后会重新创建。

| 文件 | 作用 |
|---|---|
| `waterflood_history.csv` | 水驱随注入 PV 变化的生产历史 |
| `polymerflood_history.csv` | 聚合物驱随注入 PV 变化的生产历史 |
| `waterflood_profiles.csv` | 水驱结束时的空间分布 |
| `polymerflood_profiles.csv` | 聚合物驱结束时的空间分布 |
| `comparison.png` | 水驱与聚合物驱生产指标对比图 |
| `profiles.png` | 最终饱和度、聚合物浓度和压力剖面图 |
| `summary_metrics.png` | 最终采收率、含水率、压差和质量守恒误差分组柱状图 |
| `history_curves.png` | 历史 CSV 中采收率、含水率、压差、平均饱和度和聚合物浓度曲线 |
| `summary.json` | 两种驱替方式的最终指标汇总 |

历史 CSV 的主要字段：

| 字段 | 含义 |
|---|---|
| `injected_pv` | 累计注入孔隙体积 |
| `recovery_factor` | 累计采收率 |
| `water_cut` | 生产端含水率 |
| `pressure_drop_mpa` | 注采压差，单位 MPa |
| `mean_cp_kg_m3` | 油藏平均聚合物浓度，单位 kg/m³ |

空间剖面 CSV 的主要字段：

| 字段 | 含义 |
|---|---|
| `x_m` | 网格中心位置，单位 m |
| `sw` | 含水饱和度 |
| `so` | 含油饱和度 |
| `cp_kg_m3` | 聚合物浓度，单位 kg/m³ |
| `pressure_mpa` | 压力，单位 MPa |

---

### 3.5 根目录文件

#### `run_single_case.py`

项目主程序入口，执行顺序如下：

1. 从 `config/reservoir.yaml` 读取参数；
2. 运行水驱案例；
3. 运行聚合物驱案例；
4. 调用 `polymer_sim/output.py` 保存结果；
5. 在终端打印最终采收率、含水率和质量守恒误差。

#### `requirements.txt`

记录程序所需的 Python 第三方依赖：

| 依赖 | 作用 |
|---|---|
| `numpy` | 数组运算和数值计算 |
| `matplotlib` | 绘制模拟结果图 |
| `PyYAML` | 读取 YAML 配置文件 |
| `pytest` | 执行自动化测试 |

#### `README.md`

当前说明文档，记录项目目标、目录结构、模块职责、安装方式、程序使用方法、输出结果和模型边界。

---

## 4. 程序数据流

```text
config/reservoir.yaml
        ↓
run_single_case.py
        ↓
polymer_sim/config.py
        ↓
polymer_sim/physics.py + polymer_sim/simulator.py
        ↓
水驱结果 + 聚合物驱结果
        ↓
polymer_sim/output.py
        ↓
outputs/ 中的 CSV、JSON 和 PNG
```

---

## 5. 环境要求

推荐环境：

- Python 3.10
- Python 3.11

查看当前 Python 版本：

```bash
python --version
```

---

## 6. 程序安装方法

以下命令都需要在项目根目录执行，也就是能够看到 `run_single_case.py` 的目录。

### 6.1 Windows

创建 Python 3.10 虚拟环境：

```powershell
py -3.10 -m venv .venv
```

在 PowerShell 中激活：

```powershell
.\.venv\Scripts\Activate.ps1
```

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

使用清华大学镜像安装：

```powershell
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

如果 PowerShell 禁止执行激活脚本，可在当前终端临时修改策略：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 6.2 macOS 或 Linux

创建虚拟环境：

```bash
python3 -m venv .venv
```

激活虚拟环境：

```bash
source .venv/bin/activate
```

安装依赖：

```bash
python -m pip install -r requirements.txt
```

---

## 7. 程序使用方法

### 7.1 使用默认参数运行

在项目根目录执行：

```bash
python run_single_case.py
```

程序会依次完成：

1. 水驱模拟；
2. 聚合物驱模拟；
3. 水驱与聚合物驱结果对比；
4. CSV、JSON 和 PNG 文件输出。

终端会显示类似信息：

```text
M1 simulation completed.
water   RF=..., water cut=..., mass error=...
polymer RF=..., water cut=..., mass error=...
```

### 7.2 修改模拟参数

打开：

```text
config/reservoir.yaml
```

例如，修改网格数：

```yaml
grid:
  cells: 200
```

修改聚合物注入浓度：

```yaml
polymer:
  injected_concentration_kg_m3: 2.0
```

修改终止注入孔隙体积：

```yaml
operation:
  injected_pore_volumes: 2.0
```

保存配置后重新执行：

```bash
python run_single_case.py
```

新结果会覆盖 `outputs/` 中的同名文件。若需要保留旧结果，应在重新运行前复制或重命名旧的 `outputs/`。

### 7.3 运行自动化测试

执行全部测试：

```bash
pytest -q
```

查看详细测试名称和结果：

```bash
pytest -v
```

只运行当前物理测试文件：

```bash
pytest tests/test_physics.py -v
```

### 7.4 查看运行结果

- 用 Excel、WPS 或 pandas 打开 CSV；
- 用图片查看器打开 `comparison.png` 和 `profiles.png`；
- 用文本编辑器打开 `summary.json`；
- 重点检查采收率、含水率、注采压差、饱和度前缘和质量守恒误差。

---

## 8. 当前数学与数值模型

### 8.1 有效含水饱和度

\[
S_{we}=
\frac{S_w-S_{wc}}
{1-S_{wc}-S_{or}}
\]

程序将 \(S_{we}\) 限制在 \([0,1]\) 范围内。

### 8.2 Corey 相对渗透率

\[
k_{rw}=k_{rw0}S_{we}^{n_w}
\]

\[
k_{ro}=k_{ro0}(1-S_{we})^{n_o}
\]

### 8.3 聚合物黏度

\[
\mu_p=\mu_w(1+aC_p+bC_p^2)
\]

当 \(C_p=0\) 时，\(\mu_p=\mu_w\)，对应普通水驱。

### 8.4 相流度和分流量

\[
\lambda_w=\frac{k_{rw}}{\mu_p}
\]

\[
\lambda_o=\frac{k_{ro}}{\mu_o}
\]

\[
f_w=\frac{\lambda_w}{\lambda_w+\lambda_o}
\]

聚合物通过提高水相黏度、降低水相流度，改善油水流度比。

### 8.5 输运方程

含水饱和度输运：

\[
\phi\frac{\partial S_w}{\partial t}
+u_t\frac{\partial f_w}{\partial x}=0
\]

聚合物输运：

\[
\phi\frac{\partial(S_wC_p)}{\partial t}
+u_t\frac{\partial(f_wC_p)}{\partial x}=0
\]

M1 使用压力隐式、输运显式的 IMPES 思路。输运部分采用守恒型有限体积格式，并根据 CFL 条件限制时间步。

---

## 9. M1 基础验收标准

运行结果至少应满足：

- 含水饱和度不低于束缚水饱和度；
- 含水饱和度不高于 \(1-S_{or}\)；
- 含油饱和度与含水饱和度之和接近 1；
- 聚合物浓度不出现负值；
- 压力总体从注入端向生产端下降；
- 采收率随注入过程总体不下降；
- 水相分流量保持在 0～1；
- 质量守恒误差处于可接受范围；
- 当前默认参数下，聚合物驱压差高于水驱；
- 水驱与聚合物驱结果存在可解释的差异。

聚合物驱是否一定提高某个终止 PV 下的最终采收率，还会受到原油黏度、注入浓度、终止 PV、相渗参数和数值离散等因素影响。因此，不能只使用“聚合物驱最终采收率必须更高”作为唯一正确性标准。

---

## 10. 当前模型边界

M1 用于验证基础物理趋势、数值流程和项目接口，不是完整的工业聚合物驱模拟器。

当前尚未实现：

- 聚合物吸附；
- 聚合物不可逆滞留；
- 残余阻力因子；
- 渗透率下降；
- 不可达孔隙体积；
- 剪切稀化；
- 盐度影响；
- 聚合物机械降解；
- 分子扩散和水动力弥散；
- 毛管压力；
- 重力；
- 岩石和流体压缩性；
- 非均质渗透率场；
- 二维或三维模型；
- 多井井网和井模型；
- 全隐式油水—聚合物耦合求解；
- 批量参数采样；
- 论文规模合成数据集生成；
- 机器学习模型训练和评价；
- 与 CMG 等商业模拟器的定量对照。

因此，当前结果不能直接作为真实油藏的定量预测结果。

---

## 11. 建议的后续验证

进入批量数据生成前，建议依次完成：

### 11.1 网格收敛性

分别设置：

```text
cells = 50、100、200、400
```

比较最终采收率、突破时间、含水率、压差和饱和度前缘。

### 11.2 时间步敏感性

分别设置：

```text
cfl = 0.2、0.4、0.6、0.8
```

检查结果是否逐渐趋于稳定。

### 11.3 极限情况

- 聚合物浓度为 0 时，结果应退化为水驱；
- 聚合物黏度系数为 0 时，结果应接近水驱；
- 极低注入 PV 下，采收率应接近 0；
- 提高聚合物浓度后，注采压差通常应增大。

### 11.4 守恒检查

后续应在现有水量守恒基础上继续增加：

- 油相质量守恒；
- 聚合物质量守恒；
- 累计注入量与累计产出量核对；
- 单步误差与累计误差记录。

---

## 12. 后续开发路线

### M2：批量参数模拟

- 使用 Latin Hypercube Sampling 生成参数组合；
- 批量运行模拟；
- 记录成功、失败和不合格案例；
- 保存随机种子和模拟器版本；
- 优先使用 Parquet 保存大规模数据。

### M3：数据质量验证

- 检查变量物理边界；
- 检查饱和度和质量守恒；
- 检查模拟失败样本；
- 分析参数分布、异常值和特征相关性；
- 检查机器学习特征是否存在信息泄漏。

### M4：噪声数据生成

按照论文方法生成含噪声版本，同时保留：

```text
clean_dataset.parquet
paper_noise_dataset.parquet
physical_noise_dataset.parquet
```

### M5：机器学习模型复现

计划实现：

- Linear Regression
- Polynomial Regression
- Decision Tree
- Random Forest
- Gradient Boosting
- XGBoost
- LightGBM
- Deep Neural Network
- Cascade-Forward Neural Network

主要评价指标：

- \(R^2\)
- RMSE
- MAE
- MAPE

---

## 13. 常见问题

### 13.1 提示找不到 `polymer_sim`

请确认当前终端位于项目根目录，再执行：

```bash
python run_single_case.py
```

不要直接进入 `polymer_sim/` 目录运行模块文件。

### 13.2 提示缺少 `yaml`、`numpy` 或 `matplotlib`

先激活虚拟环境，然后重新安装依赖：

```bash
python -m pip install -r requirements.txt
```

### 13.3 修改参数后结果没有变化

确认修改的是：

```text
config/reservoir.yaml
```

并确认运行的是当前项目根目录下的 `run_single_case.py`。

### 13.4 `outputs/` 可以删除吗

可以。目录中的文件都是程序运行结果，重新执行程序会自动生成。

### 13.5 当前是否已经生成论文的 163,726 条数据

没有。当前 M1 只完成水驱和聚合物驱单案例模拟。批量采样器、数据集生成器和机器学习训练模块需要在后续阶段实现。

---

## 14. 当前阶段总结

M1 已建立以下基础流程：

```text
油藏、流体和聚合物参数
        ↓
读取 YAML 配置
        ↓
计算相对渗透率、黏度和流度
        ↓
求解压力并推进饱和度与聚合物浓度
        ↓
计算采收率、含水率和注采压差
        ↓
检查质量守恒
        ↓
输出 CSV、JSON 和 PNG
```

建议先完成网格收敛性、时间步敏感性和极限情况测试，确认单案例模拟器稳定后，再进入 M2 批量数据生成。

---

## 15. 数据验收

本节用于验收 M1 单案例模拟生成的数据是否完整、可读取，并满足当前模型定义下的基础数值与物理约束。验收通过表示数据可以作为后续敏感性分析和 M2 批量数据生成的基准，但不表示结果已经通过真实油田数据或商业模拟器验证。

### 15.1 验收前准备

在项目根目录激活虚拟环境并重新运行基准案例：

```powershell
.\.venv\Scripts\Activate.ps1
python run_single_case.py
```

运行结束后，确认终端没有出现异常，并且 `outputs/` 目录已生成或更新。

### 15.2 自动化测试验收

执行：

```powershell
python -m pytest src/test_physics.py -v
```

如果项目采用 README 当前目录结构，则执行：

```powershell
python -m pytest tests/test_physics.py -v
```

当前 M1 应通过以下 3 项测试：

| 测试项 | 验收内容 | 通过条件 |
|---|---|---|
| `test_polymer_increases_water_viscosity` | 聚合物浓度对水相黏度的影响 | 聚合物浓度增加后黏度增大，且零浓度黏度等于基础水黏度 |
| `test_fractional_flow_is_bounded` | 水相分流量的范围与变化趋势 | 分流量位于 `[0, 1]`，并随含水饱和度总体不减 |
| `test_single_cases_are_physical` | 水驱与聚合物驱单案例物理约束 | 饱和度、采收率、质量守恒和压差关系全部满足断言 |

验收通过时，终端应显示：

```text
3 passed
```

只要存在 `FAILED` 或 `ERROR`，本项即不通过。应先排除配置路径、依赖、文件导入和数值计算问题，再进行输出数据验收。

### 15.3 输出文件完整性验收

检查下列文件是否存在、能够正常打开且不是空文件：

| 文件 | 必须包含的关键字段或内容 |
|---|---|
| `waterflood_history.csv` | `injected_pv`、`recovery_factor`、`water_cut`、`pressure_drop_mpa` |
| `polymerflood_history.csv` | `injected_pv`、`recovery_factor`、`water_cut`、`pressure_drop_mpa`、`mean_cp_kg_m3` |
| `waterflood_profiles.csv` | `x_m`、`sw`、`so`、`pressure_mpa` |
| `polymerflood_profiles.csv` | `x_m`、`sw`、`so`、`cp_kg_m3`、`pressure_mpa` |
| `summary.json` | 水驱与聚合物驱的最终指标及质量守恒误差 |
| `comparison.png` | 水驱和聚合物驱生产指标对比图 |
| `profiles.png` | 最终饱和度、聚合物浓度和压力剖面图 |
| `summary_metrics.png` | 最终指标分组柱状图 |
| `history_curves.png` | 主要历史字段曲线面板 |
| `results_dashboard.html` | 汇总表格、可切换曲线与指标备注的本地 Web 结果页面 |

CSV 和 JSON 中不得出现无法解释的空值、`NaN`、`inf` 或 `-inf`。历史数据行数应与配置项 `output_points` 一致，空间剖面行数应与网格数 `cells` 一致。

### 15.4 数值范围验收

水驱和聚合物驱数据均应满足：

| 指标 | 验收条件 |
|---|---|
| 累计注入孔隙体积 | `injected_pv >= 0`，并随时间单调不减 |
| 采收率 | `0 <= recovery_factor <= 1`，并随注入过程单调不减 |
| 含水率 | `0 <= water_cut <= 1` |
| 含水饱和度 | `swc <= sw <= 1 - sor` |
| 含油饱和度 | `so = 1 - sw`，允许存在浮点数舍入误差 |
| 聚合物浓度 | `cp_kg_m3 >= 0` |
| 注采压差 | `pressure_drop_mpa > 0` |
| 压力分布 | 压力总体从注入端向生产端下降 |
| 水量质量守恒误差 | `water_mass_balance_error < 1e-8` |

浮点数比较建议保留 `1e-12` 左右的数值容差，不应使用完全相等作为数组验收条件。

### 15.5 水驱与聚合物驱对比验收

在默认配置下，至少检查：

- 聚合物驱平均聚合物浓度不为负，水驱聚合物浓度应为 0；
- 聚合物驱最终注采压差高于水驱；
- 两种驱替方式的结果曲线连续，不出现无原因的跳变或振荡；
- 聚合物驱与水驱结果存在符合流度控制机理的可解释差异；
- 不强制要求聚合物驱在任意终止 PV 下的最终采收率都高于水驱。

若聚合物驱压差异常低于水驱，或两种结果完全相同，应重点检查聚合物注入浓度、黏度系数、边界条件和 `fractional_flow` 计算是否实际生效。

### 15.6 图形人工验收

打开 `comparison.png`、`profiles.png`，或启动本地 Web 结果页面，检查：

- 采收率曲线整体平滑且不下降；
- 含水率位于 0～1，不出现明显非物理尖峰；
- 压差曲线为正，聚合物注入后变化方向合理；
- 含水饱和度前缘连续，没有大面积越界或锯齿振荡；
- 聚合物浓度从注入端向生产端传播，且不出现负浓度；
- 压力由注入端向生产端总体递减。

人工验收用于发现自动化断言暂未覆盖的异常形态。即使 pytest 全部通过，图形存在明显非物理现象时也不能判定数据通过。

结果页面不依赖第三方在线资源。页面中的结果来自本次运行时嵌入的数据快照；重新运行 `python run_single_case.py` 后会自动刷新。页面已注明指标单位、验收阈值和当前一维均质模型的适用限制，展示结果时应保留这些备注。

本地 Web 启动方式：

```powershell
python serve_results.py
```

启动后浏览器会自动打开：

```text
http://127.0.0.1:8000/
```

若不希望自动打开浏览器：

```powershell
python serve_results.py --no-browser
```

若 `8000` 端口已被占用，可以改用其他端口：

```powershell
python serve_results.py --port 8080
```

默认监听 `127.0.0.1`，只有当前电脑可以访问。停止服务时在终端按 `Ctrl+C`。

### 15.7 验收结果记录

每次修改物理公式、数值格式或默认参数后，建议重新验收并记录：

```markdown
## M1 数据验收记录

- 验收日期：
- Python 版本：
- 配置文件：
- Git 提交或代码版本：
- 水驱最终采收率：
- 聚合物驱最终采收率：
- 水驱最终含水率：
- 聚合物驱最终含水率：
- 水驱质量守恒误差：
- 聚合物驱质量守恒误差：
- pytest 结果：
- 输出文件完整性：通过 / 不通过
- 数值范围检查：通过 / 不通过
- 图形人工检查：通过 / 不通过
- 最终结论：通过 / 有条件通过 / 不通过
- 异常说明：
```

### 15.8 当前验收结论

当前环境已执行：

```powershell
python -m pytest src/test_physics.py -v
```

结果为：

```text
3 passed
```

因此，M1 的基础自动化物理测试已经通过。还需确认输出文件完整性、数据中不存在 `NaN` 或无穷值，并完成人工图形检查；全部满足后，可将 M1 标记为：

> 一维均质聚合物驱单案例模拟、基础物理验证与数据验收完成。
