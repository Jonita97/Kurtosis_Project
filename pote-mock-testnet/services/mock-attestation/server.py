#!/usr/bin/env python3
from flask import Flask, request, jsonify
import hashlib
import time
import json

app = Flask(__name__)

# Simula le chiavi private dei vendor TEE
VENDOR_KEYS = {
    "vendor-a": "secret_key_vendor_a_12345",
    "vendor-b": "secret_key_vendor_b_67890", 
    "vendor-c": "secret_key_vendor_c_abcde",
}

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "ok", "service": "mock-attestation"}), 200

@app.route('/attest', methods=['POST'])
def create_attestation():
    """
    Crea un'attestazione mock per un blocco
    
    Request JSON:
    {
        "vendor_id": "vendor-a",
        "code_hash": "0xabcd...",
        "block_hash": "0x1234...",
        "block_number": 123
    }
    
    Response JSON:
    {
        "attestation_quote": {
            "vendor_id": "vendor-a",
            "code_hash": "0xabcd...",
            "block_hash": "0x1234...",
            "block_number": 123,
            "timestamp": 1234567890
        },
        "signature": "0xsignature...",
        "verified": true
    }
    """
    
    data = request.json
    
    # Validazione input
    required_fields = ['vendor_id', 'code_hash', 'block_hash', 'block_number']
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400
    
    vendor_id = data['vendor_id']
    
    # Verifica che il vendor esista
    if vendor_id not in VENDOR_KEYS:
        return jsonify({"error": f"Unknown vendor: {vendor_id}"}), 400
    
    # Crea l'attestation quote
    quote = {
        "vendor_id": vendor_id,
        "code_hash": data['code_hash'],
        "block_hash": data['block_hash'],
        "block_number": data['block_number'],
        "timestamp": int(time.time())
    }
    
    # Genera la firma (simulata)
    signature = generate_mock_signature(quote, VENDOR_KEYS[vendor_id])
    
    # Response
    attestation = {
        "attestation_quote": quote,
        "signature": signature,
        "verified": True
    }
    
    app.logger.info(f"✅ Attestation created for vendor {vendor_id}, block {data['block_number']}")
    
    return jsonify(attestation), 200

@app.route('/verify', methods=['POST'])
def verify_attestation():
    """
    Verifica un'attestazione esistente
    
    Request JSON:
    {
        "attestation_quote": {...},
        "signature": "0x..."
    }
    """
    
    data = request.json
    
    if 'attestation_quote' not in data or 'signature' not in data:
        return jsonify({"error": "Missing attestation_quote or signature"}), 400
    
    quote = data['attestation_quote']
    signature = data['signature']
    vendor_id = quote.get('vendor_id')
    
    if vendor_id not in VENDOR_KEYS:
        return jsonify({"verified": False, "error": "Unknown vendor"}), 200
    
    # Verifica la firma
    expected_signature = generate_mock_signature(quote, VENDOR_KEYS[vendor_id])
    verified = (signature == expected_signature)
    
    return jsonify({"verified": verified}), 200

def generate_mock_signature(quote_data, vendor_key):
    """
    Genera una firma mock dell'attestazione
    Simula: signature = Sign(quote_data, vendor_private_key)
    """
    # Serializza il quote in modo deterministico
    quote_str = json.dumps(quote_data, sort_keys=True)
    
    # Hash del quote + chiave vendor (simula firma)
    combined = f"{quote_str}|{vendor_key}"
    signature = hashlib.sha256(combined.encode()).hexdigest()
    
    return f"0x{signature}"

if __name__ == '__main__':
    print("🔐 Mock Attestation Service Starting...")
    print("   Vendors: vendor-a, vendor-b, vendor-c")
    app.run(host='0.0.0.0', port=8080, debug=True)