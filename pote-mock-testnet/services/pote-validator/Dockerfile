FROM python:3.11-slim

WORKDIR /app

# Installa dipendenze
RUN pip install web3 requests flask

# Copia lo script
COPY pote_consensus.py /app/

# Comando di avvio
CMD ["python", "pote_consensus.py"]