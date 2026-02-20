FROM python:3.11-slim

WORKDIR /app

# Instalar SSH e dependências 
RUN apt-get update && apt-get install -y openssh-client

# Desabilitar verificação de host (evita prompts)
RUN mkdir -p /root/.ssh && \
    echo "StrictHostKeyChecking no" >> /root/.ssh/config

# Copia o arquivo de dependências
COPY requirements.txt .

# Instala as dependências
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do backend
COPY . .

# 🔥 COPIAR AS CHAVES AQUI
COPY keys/id_migration /root/.ssh/id_migration
COPY keys/id_migration.pub /root/.ssh/id_migration.pub

# 🔥 AJUSTAR PERMISSÕES AQUI
RUN chmod 600 /root/.ssh/id_migration && \
    chmod 644 /root/.ssh/id_migration.pub

# Copia o script que corrige permissões (opcional agora)
COPY fix-perms.sh /usr/local/bin/fix-perms.sh
RUN chmod +x /usr/local/bin/fix-perms.sh

# Expõe a porta do FastAPI
EXPOSE 8000

# Usa o script como entrypoint
ENTRYPOINT ["fix-perms.sh"]

# Comando para iniciar o servidor
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
