from dataclasses import dataclass

import numpy as np

from config.config import SimulationConfig
from .physics import fractional_flow, mobilities


@dataclass
class SimulationResult:
    mode: str
    x_m: np.ndarray
    sw: np.ndarray
    cp_kg_m3: np.ndarray
    pressure_pa: np.ndarray
    history: dict[str, np.ndarray]
    water_mass_balance_error: float


def _pressure(sw: np.ndarray, cp: np.ndarray, cfg: SimulationConfig) -> np.ndarray:
    """Cell-centre pressure from constant-rate Darcy flow."""
    _, _, lt = mobilities(sw, cp, cfg)
    dx = cfg.length_m / cfg.cells
    velocity = cfg.injection_rate_m3_s / cfg.area_m2
    resistance = dx / (cfg.permeability_m2 * np.maximum(lt, 1e-30))
    drops = velocity * resistance
    return cfg.outlet_pressure_pa + np.cumsum(drops[::-1])[::-1] - 0.5 * drops


def run_simulation(cfg: SimulationConfig, polymer: bool) -> SimulationResult:
    n = cfg.cells
    dx = cfg.length_m / n
    cell_pore_volume = cfg.porosity * cfg.area_m2 * dx
    rate = cfg.injection_rate_m3_s
    target_time = cfg.injected_pore_volumes * cfg.pore_volume_m3 / rate
    # Conservative upwind transport: dt chosen from injected pore volume per cell.
    dt_cfl = cfg.cfl * cell_pore_volume / rate
    sample_times = np.linspace(0.0, target_time, cfg.output_points)

    sw = np.full(n, cfg.swc, dtype=float)
    polymer_mass = np.zeros(n, dtype=float)  # pore-volume concentration inventory
    initial_water = float(np.sum(sw) * cell_pore_volume)
    cumulative_water_in = 0.0
    cumulative_water_out = 0.0
    cumulative_oil = 0.0

    records = {k: [] for k in (
        "time_days", "injected_pv", "recovery_factor", "water_cut",
        "pressure_drop_mpa", "mean_sw", "mean_so", "mean_cp_kg_m3"
    )}

    def record(t: float) -> None:
        cp = np.divide(polymer_mass, sw, out=np.zeros_like(sw), where=sw > 1e-12)
        p = _pressure(sw, cp, cfg)
        initial_oil = (1.0 - cfg.swc) * cfg.pore_volume_m3
        records["time_days"].append(t / 86400.0)
        records["injected_pv"].append(rate * t / cfg.pore_volume_m3)
        records["recovery_factor"].append(cumulative_oil / initial_oil)
        records["water_cut"].append(float(fractional_flow(sw[-1:], cp[-1:], cfg)[0]))
        records["pressure_drop_mpa"].append((p[0] - cfg.outlet_pressure_pa) / 1e6)
        records["mean_sw"].append(float(np.mean(sw)))
        records["mean_so"].append(float(np.mean(1.0 - sw)))
        records["mean_cp_kg_m3"].append(float(np.mean(cp)))

    t = 0.0
    next_sample = 0
    while next_sample < len(sample_times):
        if t >= sample_times[next_sample] - 1e-10:
            record(t)
            next_sample += 1
            continue

        dt = min(dt_cfl, sample_times[next_sample] - t, target_time - t)
        cp = np.divide(polymer_mass, sw, out=np.zeros_like(sw), where=sw > 1e-12)
        inlet_cp = cfg.polymer_concentration_kg_m3 if polymer else 0.0

        fw_cell = fractional_flow(sw, cp, cfg)
        fw_in = float(fractional_flow(
            np.array([1.0 - cfg.sor]), np.array([inlet_cp]), cfg
        )[0])
        fw_faces = np.concatenate(([fw_in], fw_cell))
        water_flux = rate * fw_faces
        polymer_flux = water_flux * np.concatenate(([inlet_cp], cp))

        sw += dt / cell_pore_volume * (water_flux[:-1] - water_flux[1:])
        polymer_mass += dt / cell_pore_volume * (
            polymer_flux[:-1] - polymer_flux[1:]
        )
        sw = np.clip(sw, cfg.swc, 1.0 - cfg.sor)
        polymer_mass = np.clip(polymer_mass, 0.0, None)

        cumulative_water_in += water_flux[0] * dt
        cumulative_water_out += water_flux[-1] * dt
        cumulative_oil += (rate - water_flux[-1]) * dt
        t += dt

    cp = np.divide(polymer_mass, sw, out=np.zeros_like(sw), where=sw > 1e-12)
    final_water = float(np.sum(sw) * cell_pore_volume)
    water_residual = final_water - initial_water - cumulative_water_in + cumulative_water_out
    scale = max(cumulative_water_in, 1e-30)
    return SimulationResult(
        mode="polymer" if polymer else "water",
        x_m=(np.arange(n) + 0.5) * dx,
        sw=sw,
        cp_kg_m3=cp,
        pressure_pa=_pressure(sw, cp, cfg),
        history={k: np.asarray(v) for k, v in records.items()},
        water_mass_balance_error=abs(water_residual) / scale,
    )
