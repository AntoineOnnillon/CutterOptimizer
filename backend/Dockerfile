FROM python:3.11-slim

WORKDIR /app

# Installer dépendances système
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copier requirements
COPY requirements.txt .

# Installer dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier code
COPY . .

# Port par défaut
EXPOSE 8000

# Lancer app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
