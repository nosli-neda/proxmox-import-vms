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

---

## 📁 Estrutura do Projeto
proxmox-import-vms/
│
├── frontend/
│   └── index.php        # Interface web completa (HTML/CSS/JS embutidos)
│
├── backend/
│   ├── main.py          # API FastAPI
│   ├── requirements.txt
│   └── .env             # Configurações do Proxmox (host, token, etc.)
│
└── docker-compose.yml   # Orquestração dos containers

---

## ⚙️ Pré-requisitos

- Docker
- Docker Compose
- Acesso à API do Proxmox (porta 8006)
- Token de API configurado no Proxmox

---
## 🔧 Configuração do Backend

Edite o arquivo `prxmox.properties.yaml` dentro da pasta `backend/`:

spves:
  spve1:
    host: "<IP>"
    port: 8006
    storage: <storage-name>
    user: "<user-api>"
    token_name: "<token-name>"
    token_value: "<token>
    node: "<node-name>"
    verify_ssl: false
    migration_dir: "<migration directory>"




