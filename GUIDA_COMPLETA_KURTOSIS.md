# Guida Completa: Kurtosis e il Progetto PoTE Mock Network

## 📚 PARTE 1: Cos'è Kurtosis?

**Kurtosis** è una piattaforma per creare, gestire e testare ambienti distribuiti multi-container in modo **riproducibile** e **deterministico**.

### Concetti Chiave di Kurtosis

1. **Package System**: Come Docker Compose, ma più potente
2. **Starlark Language**: Linguaggio di scripting (simile a Python) per definire infrastrutture
3. **Enclave**: Ambiente isolato dove girano i tuoi servizi
4. **Determinismo**: Stesso codice = stesso risultato, sempre

### Come Funziona Kurtosis?

```
┌─────────────────────────────────────────┐
│  main.star (Starlark Script)            │
│  - Definisce l'infrastruttura           │
│  - Orchestrazione dei servizi           │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  Kurtosis Engine                        │
│  - Interpreta lo script                 │
│  - Crea containers Docker               │
│  - Gestisce networking                  │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  Enclave (Ambiente Isolato)             │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐│
│  │Service A│  │Service B│  │Service C││
│  └─────────┘  └─────────┘  └─────────┘│
└─────────────────────────────────────────┘
```

## 🎯 PARTE 2: Il Tuo Progetto - PoTE Mock Network

### Cosa Fa Questo Progetto?

Simula una **rete blockchain PoTE (Proof of Trusted Execution)** con:

- **3 Validator Node** (Geth + PoTE Consensus)
- **1 Mock Attestation Service** (simula hardware TEE come Intel SGX)

### Architettura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    PoTE Mock Network                        │
│                                                             │
│  ┌────────────────────────────────────────────────────┐   │
│  │     Mock Attestation Service (Port 8080)           │   │
│  │     - Simula Intel SGX / AMD SEV                   │   │
│  │     - Genera attestazioni firmate                  │   │
│  │     - Verifica attestazioni                        │   │
│  └────────────────────────────────────────────────────┘   │
│           ▲              ▲              ▲                  │
│           │              │              │                  │
│  ┌────────┴───┐  ┌──────┴─────┐  ┌─────┴──────┐          │
│  │ Validator 0│  │ Validator 1│  │ Validator 2│          │
│  │            │  │            │  │            │          │
│  │ ┌────────┐ │  │ ┌────────┐ │  │ ┌────────┐ │          │
│  │ │  PoTE  │ │  │ │  PoTE  │ │  │ │  PoTE  │ │          │
│  │ │Manager │ │  │ │Manager │ │  │ │Manager │ │          │
│  │ └───┬────┘ │  │ └───┬────┘ │  │ └───┬────┘ │          │
│  │     │      │  │     │      │  │     │      │          │
│  │ ┌───▼────┐ │  │ ┌───▼────┐ │  │ ┌───▼────┐ │          │
│  │ │  Geth  │ │  │ │  Geth  │ │  │ │  Geth  │ │          │
│  │ │  Node  │ │  │ │  Node  │ │  │ │  Node  │ │          │
│  │ │:8545   │ │  │ │:8545   │ │  │ │:8545   │ │          │
│  │ └────────┘ │  │ └────────┘ │  │ └────────┘ │          │
│  └────────────┘  └────────────┘  └────────────┘          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## 🔍 PARTE 3: Analisi del Codice con Kurtosis

### 1️⃣ File: `main.star` - Orchestrazione con Kurtosis

#### Sezione 1: Inizializzazione

```python
def run(plan):
    """
    PoTE Mock Network con 3 Validator
    """
    plan.print("🚀 PoTE MOCK NETWORK - Starting...")
```

**Spiegazione:**
- `def run(plan)` è il **punto di ingresso** obbligatorio di Kurtosis
- `plan` è l'oggetto fornito da Kurtosis per orchestrare i servizi
- È come `main()` in un programma normale

#### Sezione 2: Deploy del Servizio Attestation

```python
attestation_service = plan.add_service(
    name="mock-attestation",
    config=ServiceConfig(
        image="pote-mock-attestation:latest",
        ports={
            "api": PortSpec(8080, application_protocol="http"),
        },
    )
)
```

**Cosa fa Kurtosis qui:**
1. Crea un **container Docker** dall'immagine `pote-mock-attestation:latest`
2. Lo registra con nome `mock-attestation` nella rete interna
3. Espone la porta `8080` con nome logico `api`
4. Configura networking automatico (tutti i servizi possono comunicare)

**Dietro le quinte:**
```bash
# Kurtosis esegue internamente qualcosa di simile a:
docker run -d --name mock-attestation \
  --network kurtosis-network \
  -p 8080:8080 \
  pote-mock-attestation:latest
```

#### Sezione 3: Aspettare che il Servizio sia Pronto

```python
plan.wait(
    service_name="mock-attestation",
    recipe=GetHttpRequestRecipe(
        port_id="api",
        endpoint="/health",
    ),
    field="code",
    assertion="==",
    target_value=200,
    timeout="30s",
)
```

**Spiegazione:**
Questa è una delle funzionalità più potenti di Kurtosis!

- Kurtosis continua a fare richieste HTTP GET a `http://mock-attestation:8080/health`
- Aspetta finché la risposta HTTP non ha status code `200`
- Se dopo 30 secondi non è pronto, **fallisce e blocca tutto**
- Questo garantisce che i servizi si avviino nell'ordine corretto

**Senza Kurtosis** dovresti fare:
```bash
# Script bash fragile
while ! curl -s http://localhost:8080/health > /dev/null; do
  sleep 1
done
```

#### Sezione 4: Deploy dei Validator (Loop)

```python
for i in range(num_validators):
    vendor_id = vendor_ids[i]
    validator_name = "pote-validator-{}".format(i)
    geth_name = "geth-{}".format(i)

    # Deploy Geth
    geth_service = plan.add_service(
        name=geth_name,
        config=ServiceConfig(
            image="ethereum/client-go:latest",
            ports={
                "rpc": PortSpec(8545, application_protocol="http"),
                "ws": PortSpec(8546, application_protocol="http"),
            },
            cmd=[
                "--dev",
                "--http",
                "--http.addr=0.0.0.0",
                "--dev.period=3",  # Un blocco ogni 3 secondi
            ],
        )
    )
```

**Cosa succede:**
1. Kurtosis crea **3 nodi Geth** separati (`geth-0`, `geth-1`, `geth-2`)
2. Ogni nodo è isolato (modalità `--dev`)
3. Ogni nodo produce blocchi ogni **3 secondi** automaticamente
4. Ogni nodo ha la **stessa porta interna** (8545) ma Kurtosis gestisce il routing

**Networking Automatico di Kurtosis:**
```
mock-attestation  → risolve a 172.20.0.2:8080 (interno)
geth-0            → risolve a 172.20.0.3:8545 (interno)
geth-1            → risolve a 172.20.0.4:8545 (interno)
geth-2            → risolve a 172.20.0.5:8545 (interno)
```

#### Sezione 5: Deploy del Consensus Manager PoTE

```python
pote_service = plan.add_service(
    name=validator_name,
    config=ServiceConfig(
        image="pote-validator:latest",
        env_vars={
            "VENDOR_ID": vendor_id,
            "GETH_URL": "http://{}:8545".format(geth_name),
            "ATTESTATION_URL": "http://mock-attestation:8080",
            "CANONICAL_CODE_HASH": canonical_code_hash,
        },
    )
)
```

**Magia del DNS di Kurtosis:**
- `"http://{}:8545".format(geth_name)` diventa `http://geth-0:8545`
- Kurtosis risolve automaticamente `geth-0` all'IP del container
- NON serve conoscere gli IP reali!

**Environment Variables iniettate:**
```bash
VENDOR_ID=vendor-a
GETH_URL=http://geth-0:8545
ATTESTATION_URL=http://mock-attestation:8080
CANONICAL_CODE_HASH=0xabcd1234567890
```

### 2️⃣ File: `server.py` - Mock Attestation Service

#### Endpoint: `/attest`

```python
@app.route('/attest', methods=['POST'])
def create_attestation():
    data = request.json

    # Input:
    # {
    #     "vendor_id": "vendor-a",
    #     "code_hash": "0xabcd...",
    #     "block_hash": "0x1234...",
    #     "block_number": 123
    # }

    quote = {
        "vendor_id": vendor_id,
        "code_hash": data['code_hash'],
        "block_hash": data['block_hash'],
        "block_number": data['block_number'],
        "timestamp": int(time.time())
    }

    signature = generate_mock_signature(quote, VENDOR_KEYS[vendor_id])

    return jsonify({
        "attestation_quote": quote,
        "signature": signature,
        "verified": True
    })
```

**Come funziona nella rete:**

1. Il **Validator** (pote-validator-0) fa una richiesta HTTP POST:
   ```
   POST http://mock-attestation:8080/attest
   {
       "vendor_id": "vendor-a",
       "code_hash": "0xabcd1234567890",
       "block_hash": "0xabc123...",
       "block_number": 42
   }
   ```

2. Il servizio **Mock Attestation** risponde:
   ```json
   {
       "attestation_quote": {
           "vendor_id": "vendor-a",
           "code_hash": "0xabcd1234567890",
           "block_hash": "0xabc123...",
           "block_number": 42,
           "timestamp": 1701234567
       },
       "signature": "0x8f3a2b1c...",
       "verified": true
   }
   ```

3. Questo **simula** cosa farebbe Intel SGX in hardware reale

### 3️⃣ File: `pote_consensus.py` - Validator Loop

#### Inizializzazione

```python
class PoTeValidator:
    def __init__(self, vendor_id, geth_url, attestation_service_url, canonical_code_hash):
        self.vendor_id = vendor_id
        self.geth_url = geth_url  # Dalla env var: http://geth-0:8545
        self.w3 = Web3(Web3.HTTPProvider(geth_url))
```

**Connessione tramite Kurtosis:**
```
pote-validator-0 container
    │
    └─> self.w3 = Web3("http://geth-0:8545")
            │
            └─> Kurtosis DNS risolve "geth-0" → 172.20.0.3:8545
                    │
                    └─> Connesso al nodo Geth!
```

#### Main Loop - Monitoring Blocchi

```python
def run(self):
    while True:
        block = self.get_latest_block()  # Richiesta a Geth via web3

        if block and block['number'] > last_block_number:
            # 1. Nuovo blocco rilevato!
            attestation = self.create_attestation(block)

            # 2. Salva attestazione
            self.block_attestations[block_number].append(attestation)

            # 3. Verifica quorum
            if self.check_quorum(block_number):
                self.finalize_block(block_number)

        time.sleep(2)
```

**Flusso completo:**

```
Geth-0 produce blocco #42
         │
         ▼
PoTE Validator-0 rileva il blocco
         │
         ▼
Chiama POST http://mock-attestation:8080/attest
         │
         ▼
Riceve attestazione firmata
         │
         ▼
Verifica quorum (3/3 vendor)
         │
         ▼
Finalizza il blocco
```

#### Creazione Attestazione

```python
def create_attestation(self, block):
    payload = {
        "vendor_id": self.vendor_id,      # "vendor-a"
        "code_hash": self.canonical_code_hash,  # "0xabcd1234567890"
        "block_hash": block['hash'].hex(),
        "block_number": block['number']
    }

    response = requests.post(
        f"{self.attestation_service_url}/attest",
        json=payload,
        timeout=5
    )

    return response.json()
```

**Comunicazione tra servizi:**
```
Container: pote-validator-0
    ↓ HTTP POST
Container: mock-attestation
    ↓ HTTP 200 Response
Container: pote-validator-0 (riceve attestazione)
```

## 🚀 PARTE 4: Come Usare Kurtosis con Questo Progetto

### Comandi Fondamentali

```bash
# 1. Avvia l'intera rete
kurtosis run . --enclave pote-test

# 2. Vedi i servizi in esecuzione
kurtosis enclave inspect pote-test

# 3. Vedi i log di un validator
kurtosis service logs pote-test pote-validator-0 -f

# 4. Accedi all'RPC di Geth dall'host
kurtosis port print pote-test geth-0 rpc
# Output: http://127.0.0.1:32768 (porta mappata dinamicamente)

# 5. Ferma tutto
kurtosis enclave rm pote-test
```

### Cosa Succede Quando Esegui `kurtosis run`

```
1. Kurtosis legge kurtosis.yml
2. Esegue main.star → chiama run(plan)
3. Interpreta il codice Starlark
4. Crea un'enclave isolata
5. Esegue plan.add_service() per ogni servizio:
   - Pull dell'immagine Docker
   - Crea container
   - Configura networking
   - Aspetta health check (plan.wait)
6. Ritorna il controllo quando tutto è pronto
```

## 🎓 PARTE 5: Vantaggi di Kurtosis in Questo Progetto

### Senza Kurtosis (Docker Compose)

```yaml
# docker-compose.yml - Gestione manuale complessa
version: '3'
services:
  mock-attestation:
    build: ./services/mock-attestation
    ports:
      - "8080:8080"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]

  geth-0:
    image: ethereum/client-go:latest
    depends_on:
      - mock-attestation  # Non aspetta il health check!

  pote-validator-0:
    build: ./services/pote-validator
    depends_on:
      - geth-0  # Potrebbe partire prima che Geth sia pronto!
    environment:
      GETH_URL: http://geth-0:8545  # Hardcoded
```

**Problemi:**
- `depends_on` non aspetta che i servizi siano pronti
- Devi gestire manualmente le sequenze di avvio
- Difficile fare test automatizzati

### Con Kurtosis

```python
# main.star - Gestione automatica e robusta
attestation = plan.add_service(...)
plan.wait(...)  # Aspetta DAVVERO che sia pronto!

geth = plan.add_service(...)
plan.wait(...)  # Aspetta che Geth risponda su RPC!

validator = plan.add_service(...)  # Si avvia solo dopo
```

**Vantaggi:**
- Ordine garantito
- Health check robusti
- Riproducibilità totale
- Test automatizzati facili

## 📊 PARTE 6: Esempio di Esecuzione Completa

### Timeline di Avvio (gestita da Kurtosis)

```
t=0s    Kurtosis: Inizio orchestrazione
t=1s    Kurtosis: Pull immagine pote-mock-attestation:latest
t=2s    Kurtosis: Avvio container mock-attestation
t=3s    Kurtosis: Polling http://mock-attestation:8080/health
t=4s    Mock Attestation: ✅ Risponde 200 OK
t=4s    Kurtosis: ✅ plan.wait() completato
t=5s    Kurtosis: Avvio container geth-0
t=8s    Geth-0: ✅ RPC pronto
t=8s    Kurtosis: ✅ plan.wait() completato
t=9s    Kurtosis: Avvio container pote-validator-0
t=10s   PoTE Validator-0: Connesso a Geth
t=13s   Geth-0: Nuovo blocco #1 prodotto
t=13s   PoTE Validator-0: Rilevato blocco #1
t=13s   PoTE Validator-0: POST http://mock-attestation:8080/attest
t=14s   Mock Attestation: Attestazione creata
t=14s   PoTE Validator-0: ✅ Attestazione ricevuta
...
```

## 🔧 PARTE 7: Kurtosis vs Altri Tool

| Feature | Kurtosis | Docker Compose | Kubernetes |
|---------|----------|----------------|------------|
| Dichiarativo | ✅ (Starlark) | ✅ (YAML) | ✅ (YAML) |
| Programmabile | ✅ | ❌ | ❌ |
| Health Check Robusti | ✅ | ⚠️ | ✅ |
| Setup Locale | ✅ | ✅ | ❌ |
| CI/CD | ✅ | ⚠️ | ✅ |
| Curva Apprendimento | Media | Bassa | Alta |

## 💡 PARTE 8: Punti Chiave da Ricordare

### Kurtosis è come...

```
Docker Compose → Per definire servizi
      +
Terraform → Per orchestrarli programmabilmente
      +
Test Framework → Per aspettare e verificare
      =
Kurtosis!
```

### Il Piano di Esecuzione

```python
plan = {
    "add_service": lambda config: "crea container",
    "wait": lambda recipe: "aspetta condizione",
    "print": lambda msg: "stampa output",
    "upload_files": lambda files: "carica file nel container",
    "exec": lambda cmd: "esegui comando nel container",
}
```

### Networking Magico

```
Nome servizio in Kurtosis → DNS automatico

"mock-attestation" → 172.20.0.2
"geth-0"           → 172.20.0.3
"geth-1"           → 172.20.0.4
```

## 🎯 Conclusione

Questo progetto usa Kurtosis per:

1. **Orchestrare** 7 servizi (1 attestation + 3 geth + 3 validator)
2. **Garantire** che si avviino nell'ordine corretto
3. **Simulare** una rete blockchain PoTE
4. **Testare** il protocollo di consenso

Kurtosis rende tutto questo:
- **Riproducibile**: Stesso risultato ogni volta
- **Automatico**: Nessuna configurazione manuale
- **Testabile**: Facile da integrare in CI/CD
- **Veloce**: Sviluppo locale rapido

---

**Prossimi passi per te:**
1. Costruisci le immagini Docker
2. Esegui `kurtosis run .`
3. Osserva i log dei validator
4. Sperimenta modificando `main.star`
