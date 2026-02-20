![Imagem da Tela](./img/Imagem1.png)

# Proxmox Import VMs

Aplicação web para **listar VMs de hosts Proxmox** e **importá-las entre ambientes**, facilitando migrações e automações internas.  
O sistema é composto por dois serviços:

- **Frontend (Apache + PHP)** — Interface web para seleção de origem, listagem de VMs e execução das ações.
- **Backend (Python + FastAPI)** — API responsável por autenticar no Proxmox, consultar VMs e executar operações.

---

## 📌 Arquitetura
[Frontend]  →  [Backend]  →  [Proxmox API]


- O frontend faz chamadas HTTP para o backend.
- O backend se comunica com o Proxmox via API REST (`:8006/api2/json`).
- O acesso externo é feito via NAT/NGINX conforme a infraestrutura da Indra.

