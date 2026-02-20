import yaml
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "proxmox.properties.yaml"

def load_config():
    with open(CONFIG_PATH, "r") as f:
        data = yaml.safe_load(f)
    return data or {}

def get_spve_config(spve_name: str):
    config = load_config()
    spves = config.get("spves", {})
    spve = spves.get(spve_name)
    if not spve:
        raise ValueError(f"SPVE '{spve_name}' não encontrado nas properties.")
    return spve

def list_spves():
    config = load_config()
    return list(config.get("spves", {}).keys())
