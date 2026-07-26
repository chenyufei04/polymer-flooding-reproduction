from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class SimulationConfig:
    length_m: float
    area_m2: float
    cells: int
    porosity: float
    permeability_m2: float
    water_viscosity_pa_s: float
    oil_viscosity_pa_s: float
    swc: float
    sor: float
    krw0: float
    kro0: float
    nw: float
    no: float
    polymer_concentration_kg_m3: float
    polymer_a: float
    polymer_b: float
    injection_rate_m3_day: float
    outlet_pressure_pa: float
    injected_pore_volumes: float
    cfl: float
    output_points: int

    @property
    def injection_rate_m3_s(self) -> float:
        return self.injection_rate_m3_day / 86400.0

    @property
    def pore_volume_m3(self) -> float:
        return self.length_m * self.area_m2 * self.porosity


def load_config(path: str | Path) -> SimulationConfig:
    with Path(path).open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    g, r, fl = raw["grid"], raw["rock"], raw["fluid"]
    rel, pol, op = raw["relative_permeability"], raw["polymer"], raw["operation"]
    cfg = SimulationConfig(
        length_m=float(g["length_m"]),
        area_m2=float(g["area_m2"]),
        cells=int(g["cells"]),
        porosity=float(r["porosity"]),
        permeability_m2=float(r["permeability_m2"]),
        water_viscosity_pa_s=float(fl["water_viscosity_pa_s"]),
        oil_viscosity_pa_s=float(fl["oil_viscosity_pa_s"]),
        swc=float(rel["connate_water_saturation"]),
        sor=float(rel["residual_oil_saturation"]),
        krw0=float(rel["water_endpoint"]),
        kro0=float(rel["oil_endpoint"]),
        nw=float(rel["water_exponent"]),
        no=float(rel["oil_exponent"]),
        polymer_concentration_kg_m3=float(pol["injected_concentration_kg_m3"]),
        polymer_a=float(pol["viscosity_linear_coefficient_m3_kg"]),
        polymer_b=float(pol["viscosity_quadratic_coefficient_m6_kg2"]),
        injection_rate_m3_day=float(op["injection_rate_m3_day"]),
        outlet_pressure_pa=float(op["outlet_pressure_pa"]),
        injected_pore_volumes=float(op["injected_pore_volumes"]),
        cfl=float(op["cfl"]),
        output_points=int(op["output_points"]),
    )
    if cfg.swc + cfg.sor >= 1:
        raise ValueError("swc + sor must be below 1")
    if cfg.cells < 10 or not 0 < cfg.cfl <= 1:
        raise ValueError("cells must be >= 10 and CFL must be in (0, 1]")
    return cfg
