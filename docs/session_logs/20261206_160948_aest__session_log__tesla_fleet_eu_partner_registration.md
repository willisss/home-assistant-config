# Session log: Tesla Fleet EU partner registration (AB#527)

AI-WRITE-SYNC: falcon-tundra-mosaic-4718 (previous: pantry-bulbul-trellis-5862)

## Symptom
Tesla Fleet commands on Eva (Model 3) failed with "Vehicle did not recognize the key used to authorize command". Pairing via tesla.com/_ak/ha.willisss.com then failed with "This third party isn't registered with Tesla".

## Root cause
- Partner account for ha.willisss.com (app HomeAssistant2025.08) was registered only in the NA Fleet API region. The vehicle is on the EU region (EU returned 403 "This account does not have access").
- The tesla_serve_key custom component existed in /config but was not enabled in configuration.yaml, so /.well-known/appspecific/com.tesla.3p.public-key.pem returned 404, which blocked re-registration.

## Changes
- Live hotfix (Rich approved): added `tesla_serve_key:` to /config/configuration.yaml and restarted HA. The key URL now returns 200 and matches /config/tesla-public-key.pem, which matches the NA-registered key.
- POST /api/1/partner_accounts on fleet-api.prd.eu with domain ha.willisss.com succeeded. EU public_key lookup now returns the key.
- Rich re-paired the virtual key at the car. Commands confirmed working.
- Repo: this branch adds the configuration.yaml line and custom_components/tesla_serve_key. The public key .pem stays untracked because of the *.pem gitignore.

## Validation
- curl of the key URL returned 200 and its content matches the local file.
- The EU partner_accounts/public_key lookup returned the expected key.
- Rich confirmed controls work in HA.
