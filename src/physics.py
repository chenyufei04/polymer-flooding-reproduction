import numpy as np

from config.config import SimulationConfig


def effective_water_saturation(
    sw: np.ndarray,
    cfg: SimulationConfig,
) -> np.ndarray:
    """
    计算归一化有效含水饱和度。

    Se = (Sw - Swc) / (1 - Swc - Sor)
    """
    sw = np.asarray(sw, dtype=float)

    saturation_range = 1.0 - cfg.swc - cfg.sor
    if saturation_range <= 0.0:
        raise ValueError("1 - swc - sor must be greater than 0")

    se = (sw - cfg.swc) / saturation_range

    return np.clip(se, 0.0, 1.0)


def relative_permeabilities(
    sw: np.ndarray,
    cfg: SimulationConfig,
) -> tuple[np.ndarray, np.ndarray]:
    """
    使用 Corey 模型计算水相和油相相对渗透率。

    krw = krw0 * Se^nw
    kro = kro0 * (1 - Se)^no
    """
    se = effective_water_saturation(sw, cfg)

    krw = cfg.krw0 * np.power(se, cfg.nw)
    kro = cfg.kro0 * np.power(1.0 - se, cfg.no)

    return krw, kro


def polymer_viscosity(
    cp_kg_m3: np.ndarray,
    cfg: SimulationConfig,
) -> np.ndarray:
    """
    根据聚合物浓度计算聚合物水溶液黏度。

    μwp = μw * (1 + a * Cp + b * Cp²)

    参数
    ----------
    cp_kg_m3:
        聚合物浓度，单位 kg/m³。
    cfg:
        模拟配置。

    返回
    -------
    np.ndarray
        聚合物水溶液黏度，单位 Pa·s。
    """
    cp = np.asarray(cp_kg_m3, dtype=float)

    # 数值计算中不允许出现负浓度
    cp = np.maximum(cp, 0.0)

    viscosity_multiplier = (
        1.0
        + cfg.polymer_a * cp
        + cfg.polymer_b * np.square(cp)
    )

    # 防止错误参数导致黏度为零或负数
    viscosity_multiplier = np.maximum(viscosity_multiplier, 1e-12)

    return cfg.water_viscosity_pa_s * viscosity_multiplier


def mobilities(
    sw: np.ndarray,
    cp_kg_m3: np.ndarray,
    cfg: SimulationConfig,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    计算水相流度、油相流度和总流度。

    λw = krw / μwp
    λo = kro / μo
    λt = λw + λo
    """
    sw = np.asarray(sw, dtype=float)
    cp = np.asarray(cp_kg_m3, dtype=float)

    # 保证两个数组可以按照 NumPy 广播规则参与运算
    sw, cp = np.broadcast_arrays(sw, cp)

    krw, kro = relative_permeabilities(sw, cfg)
    water_viscosity = polymer_viscosity(cp, cfg)

    lambda_w = krw / np.maximum(water_viscosity, 1e-30)
    lambda_o = kro / max(cfg.oil_viscosity_pa_s, 1e-30)
    lambda_total = lambda_w + lambda_o

    return lambda_w, lambda_o, lambda_total


def fractional_flow(
    sw: np.ndarray,
    cp_kg_m3: np.ndarray,
    cfg: SimulationConfig,
) -> np.ndarray:
    """
    计算水相分流量。

    fw = λw / (λw + λo)
    """
    lambda_w, _, lambda_total = mobilities(
        sw,
        cp_kg_m3,
        cfg,
    )

    fw = np.divide(
        lambda_w,
        lambda_total,
        out=np.zeros_like(lambda_w, dtype=float),
        where=lambda_total > 1e-30,
    )

    return np.clip(fw, 0.0, 1.0)