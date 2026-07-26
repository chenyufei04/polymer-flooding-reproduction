from pathlib import Path

import numpy as np

from config.config import load_config
from src.simulator import run_simulation
from src.physics import fractional_flow, polymer_viscosity


ROOT = Path(__file__).resolve().parents[1]


def test_polymer_increases_water_viscosity():
    cfg = load_config(ROOT / "reservoir.yaml")
    values = polymer_viscosity(np.array([0.0, 1.0]), cfg)
    assert values[1] > values[0] == cfg.water_viscosity_pa_s


def test_fractional_flow_is_bounded():
    cfg = load_config(ROOT / "reservoir.yaml")
    sw = np.linspace(cfg.swc, 1.0 - cfg.sor, 100)
    fw = fractional_flow(sw, np.zeros_like(sw), cfg)
    assert np.all((fw >= 0) & (fw <= 1))
    assert np.all(np.diff(fw) >= -1e-12)


def test_single_cases_are_physical():
    cfg = load_config(ROOT / "reservoir.yaml")
    water = run_simulation(cfg, polymer=False)
    polymer = run_simulation(cfg, polymer=True)
    for result in (water, polymer):
        assert np.all(result.sw >= cfg.swc - 1e-12)
        assert np.all(result.sw <= 1.0 - cfg.sor + 1e-12)
        assert 0 <= result.history["recovery_factor"][-1] <= 1
        assert result.water_mass_balance_error < 1e-8
        assert np.all(np.diff(result.history["recovery_factor"]) >= -1e-12)
    assert polymer.history["pressure_drop_mpa"][-1] > water.history["pressure_drop_mpa"][-1]
