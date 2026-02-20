<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <title>Proxmox Migration Tool</title>
    <style>
        :root {
            --primary: #34495e;
            --accent: #f39c12;
            --bg: #eef2f3;
            --white: #ffffff;
            --soft: #dfe6e9;
            --hover: #f7f7f7;
            --selected: #d1ecf1;
            --log-bg: #1e1e1e;
            --log-text: #dcdcdc;
        }

        body {
            font-family: "Inter", "Segoe UI", Tahoma, sans-serif;
            background-color: var(--bg);
            margin: 0;
            padding: 20px;
        }

        h1 {
            text-align: center;
            color: var(--primary);
            margin-bottom: 20px;
            font-weight: 600;
        }

        .layout {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 25px;
        }

        .panel {
            background: var(--white);
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.08);
        }

        .controls {
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        select, button, input[type="text"] {
            padding: 10px 14px;
            border-radius: 6px;
            border: 1px solid #ccc;
            font-size: 14px;
        }

        button {
            background-color: var(--primary);
            color: white;
            cursor: pointer;
            border: none;
            transition: 0.3s;
        }

        button:hover {
            background-color: var(--accent);
        }

        #migrar-btn {
            padding: 12px 20px;
            font-size: 15px;
            background-color: var(--accent);
            color: white;
            border-radius: 8px;
            font-weight: 600;
            width: 100%;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
            font-size: 14px;
        }

        th, td {
            text-align: left;
            padding: 10px;
            border-bottom: 1px solid var(--soft);
        }

        th {
            background-color: var(--soft);
            color: var(--primary);
            font-weight: 600;
        }

        tr:hover {
            background-color: var(--hover);
            cursor: pointer;
        }

        .selected-row {
            background-color: var(--selected) !important;
        }

        .status-stopped { color: #e74c3c; font-weight: bold; }
        .status-running { color: #27ae60; font-weight: bold; }

        /* LOGS */
        #logs {
            background: var(--log-bg);
            color: var(--log-text);
            padding: 15px;
            border-radius: 8px;
            height: 250px;
            overflow-y: auto;
            font-family: Consolas, monospace;
            font-size: 13px;
            white-space: pre-line;
            box-shadow: inset 0 0 8px rgba(0,0,0,0.4);
        }
    </style>
</head>

<body>

    <h1>Proxmox Migration Tool</h1>

    <div class="layout">

        <!-- ORIGEM -->
        <section class="panel">
            <h2>Origem</h2>

            <div class="controls">
                <select id="select-origem"></select>
                <button onclick="listarVMs('origem')">Listar VMs</button>
            </div>

            <div class="controls">
                <input type="text" id="filtro-origem" placeholder="Filtrar por ID ou nome..." oninput="filtrarOrigem()">
            </div>

            <h3>VMs encontradas</h3>
            <table id="table-origem">
                <thead>
                    <tr>
                        <th>VMID</th>
                        <th>Nome</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody></tbody>
            </table>
        </section>

        <!-- DESTINO + MIGRAR + LOGS -->
        <section class="panel">
            <h2>Destino</h2>

            <div class="controls">
                <select id="select-destino"></select>
                <button id="migrar-btn" onclick="migrarVM()">Migrar VM Selecionada</button>
            </div>

            <h3>Logs da migração</h3>
            <div id="logs">Aguardando migração...</div>
        </section>

    </div>

    <script>
        let vmSelecionada = null;
        let vmsOrigem = []; // lista completa da origem (para filtro)

        function iniciarLogStream() {
            const logsDiv = document.getElementById("logs");
            logsDiv.textContent = "Iniciando migração...\n";

            const eventSource = new EventSource("/migracao/api/migrate/logs");

            eventSource.onmessage = function(event) {
                logsDiv.textContent += event.data + "\n";
                logsDiv.scrollTop = logsDiv.scrollHeight;
            };

            eventSource.onerror = function() {
                logsDiv.textContent += "\n[ERRO] Conexão com servidor de logs perdida.\n";
                eventSource.close();
            };

            return eventSource;
        }

        function log(msg) {
            const logs = document.getElementById("logs");
            logs.textContent += "\n" + msg;
            logs.scrollTop = logs.scrollHeight;
        }

        async function carregarSPVEs() {
            const resp = await fetch("/migracao/api/spves");
            const data = await resp.json();

            const origem = document.getElementById("select-origem");
            const destino = document.getElementById("select-destino");

            data.spves.forEach(spve => {
                origem.innerHTML += `<option value="${spve}">${spve}</option>`;
                destino.innerHTML += `<option value="${spve}">${spve}</option>`;
            });
        }

        async function listarVMs(lado) {
            const select = document.getElementById(`select-${lado}`);
            const tabelaBody = document.getElementById(`table-${lado}`).querySelector("tbody");

            tabelaBody.innerHTML = "";

            const resp = await fetch(`/migracao/api/vms?spve=${select.value}`);
            const data = await resp.json();

            if (lado === "origem") {
                // guarda lista completa para filtro
                vmsOrigem = data.vms.slice();

                // ordena por VMID crescente
                vmsOrigem.sort((a, b) => a.vmid - b.vmid);

                renderizarTabelaOrigem(vmsOrigem);
            } else {
                // se um dia quiser listar VMs do destino, pode tratar aqui
                data.vms.sort((a, b) => a.vmid - b.vmid);
                data.vms.forEach(vm => {
                    const tr = document.createElement("tr");
                    tr.innerHTML = `
                        <td>${vm.vmid}</td>
                        <td>${vm.name}</td>
                        <td class="status-${vm.status}">${vm.status}</td>
                    `;
                    tabelaBody.appendChild(tr);
                });
            }
        }

        function renderizarTabelaOrigem(lista) {
            const tabelaBody = document.getElementById("table-origem").querySelector("tbody");
            tabelaBody.innerHTML = "";

            lista.forEach(vm => {
                const tr = document.createElement("tr");
                tr.onclick = () => selecionarVM(tr, vm);

                tr.innerHTML = `
                    <td>${vm.vmid}</td>
                    <td>${vm.name}</td>
                    <td class="status-${vm.status}">${vm.status}</td>
                `;

                tabelaBody.appendChild(tr);
            });
        }

        function filtrarOrigem() {
            const termo = document.getElementById("filtro-origem").value.toLowerCase();

            const filtradas = vmsOrigem.filter(vm =>
                vm.vmid.toString().includes(termo) ||
                (vm.name && vm.name.toLowerCase().includes(termo))
            );

            renderizarTabelaOrigem(filtradas);
        }

        function selecionarVM(tr, vm) {
            document.querySelectorAll("#table-origem tr").forEach(row => row.classList.remove("selected-row"));
            tr.classList.add("selected-row");
            vmSelecionada = vm;
            log(`VM selecionada: ${vm.vmid} (${vm.name})`);
        }

        async function migrarVM() {
            if (!vmSelecionada) {
                alert("Selecione uma VM primeiro.");
                return;
            }

            const origem = document.getElementById("select-origem").value;
            const destino = document.getElementById("select-destino").value;

            if (origem === destino) {
                alert("Origem e destino não podem ser iguais.");
                return;
            }

            // BLOQUEAR BOTÃO
            const btn = document.getElementById("migrar-btn");
            btn.disabled = true;
            btn.innerText = "Migrando...";

            // Iniciar stream de logs
            const stream = iniciarLogStream();

            try {
                const resp = await fetch("/migracao/api/migrate", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        origem: origem,
                        destino: destino,
                        vmid: vmSelecionada.vmid
                    })
                });

                if (!resp.ok) {
                    log("❌ Erro na migração.");
                } else {
                    log("✅ Migração concluída.");
                }

            } catch (e) {
                log("❌ Erro de comunicação com o backend.");
            }

            // DESBLOQUEAR BOTÃO
            btn.disabled = false;
            btn.innerText = "Migrar VM Selecionada";
        }


        carregarSPVEs();
    </script>

</body>
</html>
