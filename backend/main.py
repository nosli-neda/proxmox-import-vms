from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import asyncio

log_queue = asyncio.Queue()

from config import list_spves
from proxmox_client import list_vms

# -------------------------
# IMPORTS PARA MIGRAÇÃO
# -------------------------
from pydantic import BaseModel
import yaml
import subprocess
from proxmoxer import ProxmoxAPI

# -------------------------
# CARREGAR CONFIGURAÇÃO
# -------------------------
with open("proxmox.properties.yaml", "r") as f:
    CONFIG = yaml.safe_load(f)

# -------------------------
# FASTAPI
# -------------------------
app = FastAPI(
    title="Proxmox Migration Backend"
    root_path="/migracao/api"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# CONFIGURAÇÃO DOS ENDPOINTS
# -------------------------
# LISTAR SPVEs /spves
@app.get("/spves")
def get_spves():
    return {"spves": list_spves()}

# LISTAR VMs /vms
@app.get("/vms")
def get_vms(spve: str = Query(...)):
    try:
        vms = list_vms(spve)
        return {"spve": spve, "vms": vms}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------
# MODELO DA REQUISIÇÃO
# -------------------------
class MigrationRequest(BaseModel):
    origem: str
    destino: str
    vmid: int

# -------------------------
# FUNÇÕES AUXILIARES
# -------------------------
def log(msg):
    print(msg, flush=True)
    try:
        log_queue.put_nowait(msg)
    except:
        pass

# CONFIGURA CHAVE SSH
SSH_KEY = "/root/.ssh/id_migration"

def run(cmd):
    full = f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no {cmd}"
    log(f"Executando: {full}")
    result = subprocess.run(full, shell=True, capture_output=True, text=True)

    if result.stdout:
        log(result.stdout)
    if result.stderr:
        log(result.stderr)

    return result.returncode == 0

def ssh(host, command):
    full = f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no root@{host} '{command}'"
    log(f"Executando: {full}")
    result = subprocess.run(full, shell=True, capture_output=True, text=True)

    if result.stdout:
        log(result.stdout)
    if result.stderr:
        log(result.stderr)

    return result.returncode == 0

def scp(src, dst):
    full = f"scp -i {SSH_KEY} -o StrictHostKeyChecking=no {src} {dst}"
    log(f"Executando: {full}")
    result = subprocess.run(full, shell=True, capture_output=True, text=True)

    if result.stdout:
        log(result.stdout)
    if result.stderr:
        log(result.stderr)

    return result.returncode == 0

def get_proxmox(node):
    cfg = CONFIG["spves"][node]
    return ProxmoxAPI(
        cfg["host"],
        user=cfg["user"],
        token_name=cfg["token_name"],
        token_value=cfg["token_value"],
        verify_ssl=False
    )

def get_next_vmid(pmx):
    used = [int(v["vmid"]) for v in pmx.cluster.resources.get(type="vm")]
    vmid = 100
    while vmid in used:
        vmid += 1
    return vmid

# -------------------------
# ENDPOINT DE MIGRAÇÃO
# -------------------------
@app.post("/migrate")
def migrate(req: MigrationRequest):
    # Normalizar entrada
    origem = req.origem.strip()
    destino = req.destino.strip()
    vmid_origem = req.vmid

    log("=== MIGRAÇÃO INICIADA ===")
    log(f"Origem: {origem}")
    log(f"Destino: {destino}")
    log(f"VMID origem: {vmid_origem}")

    if origem == destino:
        raise HTTPException(400, "Origem e destino não podem ser iguais")

    # Pega config dos nós
    cfg_origem = CONFIG["spves"][origem]
    cfg_destino = CONFIG["spves"][destino]

    host_origem = cfg_origem["host"]
    host_destino = cfg_destino["host"]
    node_origem = cfg_origem["node"]
    node_destino = cfg_destino["node"]

    origem_dir = cfg_origem["migration_dir"]
    destino_dir = cfg_destino["migration_dir"]
    storage_destino = cfg_destino["storage"]

    # Conectar nos Proxmox
    pmx_origem = get_proxmox(origem)
    pmx_destino = get_proxmox(destino)

    # 0. Obter nome original da VM
    log("Obtendo nome original da VM...")

    vms = pmx_origem.cluster.resources.get(type="vm")
    vm_info = next((v for v in vms if int(v["vmid"]) == vmid_origem), None)

    if vm_info:
        nome_original = vm_info.get("name", f"vm-{vmid_origem}")
    else:
        nome_original = f"vm-{vmid_origem}"

    log(f"Nome original detectado: {nome_original}")

    # 1. Parar VM
    log("Parando VM no SPVE origem...")
    try:
        pmx_origem.nodes(node_origem).qemu(vmid_origem).status.stop.post()
    except:
        log("VM já estava desligada.")

    # 2. Exportar VM via vzdump
    log("Exportando VM para arquivo (vzdump)...")
    dump_cmd = f"vzdump {vmid_origem} --dumpdir {origem_dir} --compress zstd --mode stop"

    if not ssh(host_origem, dump_cmd):
        raise HTTPException(500, "Falha ao exportar VM")

    # 2.1 Descobrir o arquivo gerado
    find_cmd = f"ls -t {origem_dir}/vzdump-qemu-{vmid_origem}-*.vma.zst | head -n 1"
    result = subprocess.run(
        f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no root@{host_origem} '{find_cmd}'",
        shell=True, capture_output=True, text=True
    )

    export_file = result.stdout.strip()
    log(f"Arquivo exportado: {export_file}")

    if not export_file:
        raise HTTPException(500, "Não foi possível localizar o arquivo gerado pelo vzdump")

    # 3. Copiar para destino
    log("Copiando arquivo para o SPVE destino...")
    if not scp(f"root@{host_origem}:{export_file}", f"root@{host_destino}:{destino_dir}/"):
        raise HTTPException(500, "Falha ao copiar arquivo para o destino")

    import_file = f"{destino_dir}/{export_file.split('/')[-1]}"

    # 4. Validar VMID disponível no destino
    log("Validando VMID disponível no destino...")
    vmid_destino = get_next_vmid(pmx_destino)
    log(f"VMID destino escolhido: {vmid_destino}")


    # 5. Criar VM no destino
    log("Criando VM no destino...")
    pmx_destino.nodes(node_destino).qemu.post(
        vmid=vmid_destino,
        name=nome_original
    )

    # 6. Importar disco no destino
    log("Importando disco no destino...")
    if not ssh(host_destino, f"qm importdisk {vmid_destino} {import_file} {storage_destino}"):
        raise HTTPException(500, "Falha ao importar disco no destino")

    # 7. Descobrir nome REAL do disco importado
    log("Descobrindo nome real do disco importado...")

    get_disk_cmd = f"qm config {vmid_destino} | grep unused | cut -d' ' -f2"

    result = subprocess.run(
        f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no root@{host_destino} \"{get_disk_cmd}\"",
        shell=True, capture_output=True, text=True
    )

    disk_real = result.stdout.strip()

    log(f"Disco detectado: {disk_real}")

    if not disk_real:
        raise HTTPException(500, "Não foi possível identificar o disco importado")

    # 8. Anexar disco usando o nome real
    log("Anexando disco à VM...")
    if not ssh(host_destino, f"qm set {vmid_destino} --scsi0 {disk_real}"):
        raise HTTPException(500, "Falha ao anexar disco")


    # 9. Ligar VM
    log("Ligando VM no destino...")
    pmx_destino.nodes(node_destino).qemu(vmid_destino).status.start.post()

    # 10. Limpar arquivos temporários
    log("Limpando arquivos temporários...")
    ssh(host_origem, f"rm -f {export_file}")
    ssh(host_destino, f"rm -f {import_file}")

    log("=== MIGRAÇÃO CONCLUÍDA COM SUCESSO ===")
    return {
        "status": "ok",
        "vmid_destino": vmid_destino
    }

# Endpoint Migrate/Logs
@app.get("/migrate/logs")
async def stream_logs():
    async def event_generator():
        while True:
            msg = await log_queue.get()
            yield f"data: {msg}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
