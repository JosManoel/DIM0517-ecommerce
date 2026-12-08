FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependências primeiro: a camada fica em cache enquanto o requirements.txt não mudar.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Só o código da aplicação vai para a imagem.
COPY src ./src

EXPOSE 5000

# O app.py só liga em 127.0.0.1; dentro do container a API precisa ouvir em 0.0.0.0.
CMD ["python", "-c", "from src.api.app import create_app; create_app().run(host='0.0.0.0', port=5000)"]