FROM python:3.11-slim

WORKDIR /app

# Installa Flask
RUN pip install flask

# Copia il server
COPY server.py /app/

# Esponi la porta
EXPOSE 8080

# Comando di avvio
CMD ["python", "server.py"]