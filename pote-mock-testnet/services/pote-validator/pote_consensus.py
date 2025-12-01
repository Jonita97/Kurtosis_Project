#!/usr/bin/env python3
"""
PoTE Validator - Mock Consensus Manager

Questo script:
1. Monitora i nuovi blocchi prodotti da Geth
2. Richiede attestazioni al Mock Attestation Service
3. Verifica le attestazioni degli altri validator
4. Decide se finalizzare il blocco (quorum 3/3 vendor)
"""

import requests
import time
import json
import os
import sys
from web3 import Web3

class PoTeValidator:
    def __init__(self, vendor_id, geth_url, attestation_service_url, canonical_code_hash):
        self.vendor_id = vendor_id
        self.geth_url = geth_url
        self.attestation_service_url = attestation_service_url
        self.canonical_code_hash = canonical_code_hash
        
        # Connessione a Geth
        self.w3 = Web3(Web3.HTTPProvider(geth_url))
        
        # Storage delle attestazioni ricevute
        self.block_attestations = {}  # block_number -> [attestations]
        
        print(f"🚀 PoTE Validator Started")
        print(f"   Vendor ID: {vendor_id}")
        print(f"   Geth: {geth_url}")
        print(f"   Attestation Service: {attestation_service_url}")
        print(f"   Canonical Code Hash: {canonical_code_hash}")
    
    def wait_for_geth(self):
        """Aspetta che Geth sia pronto"""
        print("⏳ Waiting for Geth to be ready...")
        while True:
            try:
                if self.w3.is_connected():
                    print("✅ Connected to Geth")
                    break
            except Exception as e:
                print(f"   Waiting... ({e})")
                time.sleep(2)
    
    def get_latest_block(self):
        """Ottieni l'ultimo blocco dalla blockchain"""
        try:
            return self.w3.eth.get_block('latest')
        except Exception as e:
            print(f"❌ Error getting latest block: {e}")
            return None
    
    def create_attestation(self, block):
        """
        Crea un'attestazione per un blocco tramite il Mock Attestation Service
        """
        block_hash = block['hash'].hex()
        block_number = block['number']
        
        print(f"\n📝 Creating attestation for block #{block_number}")
        
        payload = {
            "vendor_id": self.vendor_id,
            "code_hash": self.canonical_code_hash,
            "block_hash": block_hash,
            "block_number": block_number
        }
        
        try:
            response = requests.post(
                f"{self.attestation_service_url}/attest",
                json=payload,
                timeout=5
            )
            
            if response.status_code == 200:
                attestation = response.json()
                print(f"   ✅ Attestation created: {attestation['signature'][:16]}...")
                return attestation
            else:
                print(f"   ❌ Failed to create attestation: {response.text}")
                return None
                
        except Exception as e:
            print(f"   ❌ Error creating attestation: {e}")
            return None
    
    def verify_attestation(self, attestation):
        """
        Verifica un'attestazione ricevuta da un altro validator
        """
        try:
            response = requests.post(
                f"{self.attestation_service_url}/verify",
                json=attestation,
                timeout=5
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('verified', False)
            else:
                return False
                
        except Exception as e:
            print(f"   ❌ Error verifying attestation: {e}")
            return False
    
    def check_quorum(self, block_number):
        """
        Verifica se abbiamo quorum per finalizzare un blocco
        
        Quorum = attestazioni valide da almeno 3 vendor diversi
        """
        if block_number not in self.block_attestations:
            return False
        
        attestations = self.block_attestations[block_number]
        
        # Conta vendor unici
        unique_vendors = set()
        for att in attestations:
            if self.verify_attestation(att):
                vendor_id = att['attestation_quote']['vendor_id']
                unique_vendors.add(vendor_id)
        
        # Quorum: 3 vendor su 3 (per ora tutti e 3)
        has_quorum = len(unique_vendors) >= 3
        
        if has_quorum:
            print(f"\n🎉 QUORUM REACHED for block #{block_number}")
            print(f"   Vendors: {unique_vendors}")
        
        return has_quorum
    
    def finalize_block(self, block_number):
        """
        Finalizza un blocco (deterministic finality)
        """
        print(f"\n✅ BLOCK #{block_number} FINALIZED (PoTE Deterministic Finality)")
        
        # In una implementazione reale:
        # - Questo blocco non può più essere revertito
        # - Viene marcato come finalized on-chain
        # - Gli smart contract possono fidarsi di questo stato
        
        # Per ora, log semplice
        print(f"   📊 Attestations: {len(self.block_attestations[block_number])}")
    
    def run(self):
        """
        Main loop del validator
        """
        self.wait_for_geth()
        
        last_block_number = 0
        
        print("\n👀 Monitoring blockchain for new blocks...")
        print("=" * 60)
        
        while True:
            try:
                # Ottieni ultimo blocco
                block = self.get_latest_block()
                
                if block and block['number'] > last_block_number:
                    block_number = block['number']
                    
                    print(f"\n🆕 New block detected: #{block_number}")
                    
                    # 1. Crea attestazione per questo blocco
                    attestation = self.create_attestation(block)
                    
                    if attestation:
                        # 2. Salva la nostra attestazione
                        if block_number not in self.block_attestations:
                            self.block_attestations[block_number] = []
                        
                        self.block_attestations[block_number].append(attestation)
                        
                        # 3. In una rete reale, broadcasteremmo l'attestazione
                        #    agli altri validator via P2P
                        # 4. Simula ricezione attestazioni da altri (per ora)
                        #    In realtà aspetteremmo messaggi P2P
                        
                        # 5. Verifica quorum
                        if self.check_quorum(block_number):
                            self.finalize_block(block_number)
                    
                    last_block_number = block_number
                
                # Polling ogni 2 secondi
                time.sleep(2)
                
            except KeyboardInterrupt:
                print("\n\n👋 Shutting down validator...")
                sys.exit(0)
            except Exception as e:
                print(f"❌ Error in main loop: {e}")
                time.sleep(5)

if __name__ == "__main__":
    # Parametri da environment variables
    VENDOR_ID = os.getenv("VENDOR_ID", "vendor-a")
    GETH_URL = os.getenv("GETH_URL", "http://localhost:8545")
    ATTESTATION_URL = os.getenv("ATTESTATION_URL", "http://mock-attestation:8080")
    CANONICAL_CODE_HASH = os.getenv("CANONICAL_CODE_HASH", "0xabcd1234567890")
    
    # Crea e avvia validator
    validator = PoTeValidator(
        vendor_id=VENDOR_ID,
        geth_url=GETH_URL,
        attestation_service_url=ATTESTATION_URL,
        canonical_code_hash=CANONICAL_CODE_HASH
    )
    
    validator.run()