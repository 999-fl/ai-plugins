# Oracle Cloud Always Free deployment

This is the recommended route for a free-usage cloud host that does not depend on your Windows laptop. The installer runs in Oracle Cloud Shell, so no local Windows setup or SSH tooling is required.

## Before running it

1. Create one Oracle Cloud Free Tier account at https://signup.oraclecloud.com.
2. Oracle requires a supported credit/debit card for identity verification. A temporary authorisation hold may appear; Oracle says it is removed automatically. Do not upgrade the tenancy to Pay As You Go for this deployment.
3. Wait until the OCI Console opens and Always Free resources are available in your home region.
4. Create a free DuckDNS account at https://www.duckdns.org, register a subdomain and copy its account token.
5. In the OCI Console, open Cloud Shell from the top navigation bar.

Oracle's current Always Free compute allowance includes up to 2 OCPUs and 12 GB RAM on Ampere A1, plus 200 GB combined block storage. The script requests 2 OCPUs, 12 GB RAM and a 100 GB boot volume. Always Free capacity is limited to eligible resources in the tenancy's home region. Oracle can report out-of-capacity errors and may reclaim idle compute instances. This is not unlimited hosting or a guaranteed SLA.

## Run the one-file installer

Paste this into Oracle Cloud Shell:

~~~bash
curl -fsSL https://raw.githubusercontent.com/999-fl/ai-plugins/feat/code-intelligence-cloud-installer/Deploy-Code-Intelligence-Studio-Oracle.sh -o Deploy-Code-Intelligence-Studio-Oracle.sh
bash Deploy-Code-Intelligence-Studio-Oracle.sh
~~~

The script:
- Uses the OCI CLI already configured in Cloud Shell.
- Creates a VCN, internet gateway, route table and subnet.
- Opens HTTP/HTTPS publicly and restricts SSH to the Cloud Shell public IP used during setup.
- Creates an SSH key pair in the Cloud Shell home directory.
- Launches an Ubuntu 24.04 ARM VM using the Always Free A1 shape and a 100 GB boot volume.
- Installs Docker, clones this repository branch, builds the application and starts the PWA.
- Uses DuckDNS to keep the hostname pointed at the VM and Caddy to request/renew HTTPS certificates.
- Creates random app and MCP credentials and stores the install details in ~/cis-install-details.txt with owner-only permissions.

The script waits for the HTTPS /api/health endpoint before reporting success. If OCI has no A1 capacity in your home region, it stops with an error; retry later or use another supported host. Do not create extra paid resources to work around capacity.

## After installation

- Open the printed HTTPS URL on Android in Chrome, then choose Install app or Add to Home screen.
- Use the same URL from Windows or any modern browser.
- Save the app password and MCP bearer token in a password manager. The MCP token grants access to the connected engineering tools.
- The Windows PC is no longer required once deployment is complete.
- The SSH private key remains in Cloud Shell at ~/.ssh/cis-oci-key. SSH ingress is limited to the Cloud Shell IP used during installation; if that IP changes, adjust the OCI security list before trying to SSH from a new session.
- Keep the VM and its boot volume. Deleting them removes application data. Docker named volumes store the app's workspace snapshots and SQLite memory on the VM's persistent boot disk.

## Cost and reliability boundaries

Oracle's Always Free resources remain free within the published quotas, but they are not unlimited. The 2 OCPU / 12 GB allowance, 200 GB block storage and network quotas are shared with any other Always Free resources in the tenancy. Do not add resources that are not marked Always Free. Oracle may reclaim idle Always Free compute instances if its documented CPU, network and (for A1) memory utilisation criteria are met over a seven-day period. A new instance may also be unavailable because of regional capacity.

DuckDNS provides a free hostname and update API. Caddy requires the hostname to resolve to the VM and inbound ports 80/443 to be reachable before it can obtain a publicly trusted certificate. Keep the DuckDNS updater running.

## Troubleshooting

- OCI authentication/config error: run from the Cloud Shell opened inside the same tenancy, not a random terminal.
- A1 out of capacity: no resource was launched; retry later. Do not select a paid shape.
- SSH timeout: confirm the VM is RUNNING and wait for cloud-init. The security list allows SSH only from the Cloud Shell IP captured during installation.
- TLS/health check timeout: check that the DuckDNS subdomain and token are correct, DNS resolves to the printed public IP, and ports 80/443 are open. SSH from the same Cloud Shell session and run sudo docker compose -f /opt/cis/compose.yaml logs --tail=150.
- App logs: sudo docker compose -f /opt/cis/compose.yaml logs app.
- Proxy logs: sudo docker compose -f /opt/cis/compose.yaml logs caddy.

## Security limitations

This remains a private single-owner early release. File-write and configured test/quality tools execute with the cloud service user's permissions and are not sandboxed. Only import repositories you trust. The DuckDNS token and app secrets are stored in root-readable files on the VM; do not share the VM or its credentials. SQLite memory is not encrypted by this package.
