def run(plan):
    """
    PoTE Mock Network con 3 Validator
    """
    
    plan.print("=" * 60)
    plan.print("🚀 PoTE MOCK NETWORK - Starting...")
    plan.print("=" * 60)
    
    # Parametri
    num_validators = 3
    canonical_code_hash = "0xabcd1234567890"
    vendor_ids = ["vendor-a", "vendor-b", "vendor-c"]
    
    # STEP 1: Deploy Mock Attestation Service
    plan.print("📋 STEP 1: Deploying Mock Attestation Service...")
    
    attestation_service = plan.add_service(
        name="mock-attestation",
        config=ServiceConfig(
            image="pote-mock-attestation:latest",
            ports={
                "api": PortSpec(8080, application_protocol="http"),
            },
        )
    )
    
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
    
    plan.print("   ✅ Mock Attestation Service is UP")
    
    # STEP 2: Deploy Geth Nodes + PoTE Validators
    plan.print("\n📋 STEP 2: Deploying PoTE Validators...")
    
    validators = []
    
    for i in range(num_validators):
        vendor_id = vendor_ids[i]
        validator_name = "pote-validator-{}".format(i)
        geth_name = "geth-{}".format(i)
        
        plan.print("   Deploying {} ({})...".format(validator_name, vendor_id))
        
        # Deploy Geth (EL) - SENZA P2P per ora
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
                    "--http.api=eth,net,web3,debug,txpool",
                    "--http.corsdomain=*",
                    "--http.vhosts=*",
                    "--ws",
                    "--ws.addr=0.0.0.0",
                    "--ws.api=eth,net,web3",
                    "--ws.origins=*",
                    # Auto-mining per generare blocchi
                    "--dev.period=3",  # Un blocco ogni 3 secondi
                ],
            )
        )
        
        # Aspetta che Geth sia pronto
        plan.wait(
            service_name=geth_name,
            recipe=GetHttpRequestRecipe(
                port_id="rpc",
                endpoint="/",
            ),
            field="code",
            assertion="==",
            target_value=200,
            timeout="1m",
        )
        
        # Deploy PoTE Consensus Manager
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
        
        validators.append({
            "name": validator_name,
            "vendor": vendor_id,
            "geth": geth_name,
        })
    
    # Output
    plan.print("\n" + "=" * 60)
    plan.print("✅ PoTE Network Deployed!")
    plan.print("=" * 60)
    plan.print("📊 Network Statistics:")
    plan.print("   Validators: {}".format(num_validators))
    plan.print("   Canonical Code Hash: {}".format(canonical_code_hash))
    plan.print("")
    plan.print("🌐 RPC Endpoints (access from host):")
    plan.print("   Use: kurtosis port print pote-test <service-name> rpc")
    plan.print("")
    plan.print("🔍 To view logs:")
    for i in range(num_validators):
        plan.print("   kurtosis service logs pote-test pote-validator-{} -f".format(i))
    plan.print("=" * 60)