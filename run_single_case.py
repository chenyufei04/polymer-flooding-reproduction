from pathlib import Path

from config.config import load_config
from src.simulator import run_simulation
from src.output import save_results


ROOT = Path(__file__).resolve().parent


def main() -> None:
    cfg = load_config(ROOT / "reservoir.yaml")
    water = run_simulation(cfg, polymer=False)
    polymer = run_simulation(cfg, polymer=True)
    save_results(water, polymer, ROOT / "outputs")
    print("M1 simulation completed.")
    for result in (water, polymer):
        print(
            f"{result.mode:7s} RF={result.history['recovery_factor'][-1]:.4f}, "
            f"water cut={result.history['water_cut'][-1]:.4f}, "
            f"mass error={result.water_mass_balance_error:.3e}"
        )


if __name__ == "__main__":
    main()
