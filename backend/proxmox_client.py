from proxmoxer import ProxmoxAPI
from config import get_spve_config

def get_proxmox_connection(spve_name: str) -> ProxmoxAPI:
    spve = get_spve_config(spve_name)


    proxmox = ProxmoxAPI(
        host=spve["host"],
        port=spve.get("port", 8006),
        user=spve["user"],
        token_name=spve["token_name"],
        token_value=spve["token_value"],
        verify_ssl=spve["verify_ssl"]
    )


    return proxmox


def list_vms(spve_name: str):
    spve = get_spve_config(spve_name)
    proxmox = get_proxmox_connection(spve_name)

    node_name = spve["node"].lower()

    try:
        return proxmox.nodes(node_name).qemu.get()
    except Exception as e:
        print("ERRO AO LISTAR VMs:", e)
        raise
