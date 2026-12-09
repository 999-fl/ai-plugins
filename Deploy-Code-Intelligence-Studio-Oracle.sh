#!/usr/bin/env bash
# Run from Oracle Cloud Shell. Provisions Code Intelligence Studio on OCI Always Free-eligible compute.
set -Eeuo pipefail
umask 077
REPO="https://github.com/999-fl/ai-plugins.git"
BRANCH="feat/code-intelligence-cloud-installer"
TMP="$(mktemp -d)"
KEY="$HOME/.ssh/cis-oci-key"
cleanup(){ unset APP_PASSWORD APP_SECRET MCP_TOKEN DUCKDNS_TOKEN; rm -rf "$TMP"; }
trap cleanup EXIT
fail(){ echo "ERROR: $*" >&2; exit 1; }
for c in oci jq curl ssh ssh-keygen openssl; do command -v "$c" >/dev/null || fail "Run this in Oracle Cloud Shell; missing $c."; done

echo "CODE INTELLIGENCE STUDIO — ORACLE ALWAYS FREE DEPLOYER"
echo "Oracle may reclaim idle free VMs; regional capacity is not guaranteed."
read -r -p "Type DEPLOY to continue: " OK
[[ "$OK" == DEPLOY ]] || fail "Cancelled."

TENANCY="$(awk -F= '$0=="[DEFAULT]"{f=1;next}/^\[/{f=0}f&&$1~/^[[:space:]]*tenancy[[:space:]]*$/{gsub(/[[:space:]]/,"",$2);print $2;exit}' "$HOME/.oci/config" 2>/dev/null || true)"
REGION="$(awk -F= '$0=="[DEFAULT]"{f=1;next}/^\[/{f=0}f&&$1~/^[[:space:]]*region[[:space:]]*$/{gsub(/[[:space:]]/,"",$2);print $2;exit}' "$HOME/.oci/config" 2>/dev/null || true)"
[[ -n "$TENANCY" && -n "$REGION" ]] || fail "OCI CLI config not found. Open this terminal from Oracle Cloud Console > Cloud Shell."
oci iam availability-domain list -c "$TENANCY" >/dev/null || fail "OCI authentication failed."

read -r -p "DuckDNS subdomain (without .duckdns.org): " SUBDOMAIN
[[ "$SUBDOMAIN" =~ ^[a-zA-Z0-9-]{1,63}$ ]] || fail "Invalid DuckDNS subdomain."
read -r -s -p "DuckDNS account token: " DUCKDNS_TOKEN; echo
[[ -n "$DUCKDNS_TOKEN" ]] || fail "DuckDNS token is required."
DOMAIN="$SUBDOMAIN.duckdns.org"
AD="$(oci iam availability-domain list -c "$TENANCY" --query 'data[0].name' --raw-output)"
IMAGE="$(oci compute image list -c "$TENANCY" --operating-system "Canonical Ubuntu" --operating-system-version "24.04" --shape "VM.Standard.A1.Flex" --all --sort-by TIMECREATED --sort-order DESC --query 'data[0].id' --raw-output)"
[[ -n "$IMAGE" && "$IMAGE" != None ]] || fail "No Ubuntu 24.04 ARM image found in $REGION."

IP="$(curl -4fsS --max-time 15 https://api.ipify.org)"
[[ "$IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || fail "Could not determine Cloud Shell public IP."
mkdir -p "$HOME/.ssh"
if [[ ! -f "$KEY" ]]; then ssh-keygen -q -t rsa -b 4096 -N "" -f "$KEY" -C cis-oci
elif [[ ! -f "$KEY.pub" ]]; then ssh-keygen -y -f "$KEY" > "$KEY.pub"; fi
chmod 600 "$KEY"; chmod 644 "$KEY.pub"

SUFFIX="$(openssl rand -hex 3)"
echo "Creating virtual network..."
VCN="$(oci network vcn create -c "$TENANCY" --display-name "cis-vcn-$SUFFIX" --dns-label "cis$SUFFIX" --cidr-block 10.0.0.0/16 --wait-for-state AVAILABLE)"
VCN_ID="$(jq -r '.data.id' <<<"$VCN")"
RT_ID="$(jq -r '.data."default-route-table-id"' <<<"$VCN")"
SL_ID="$(jq -r '.data."default-security-list-id"' <<<"$VCN")"
IGW="$(oci network internet-gateway create -c "$TENANCY" --vcn-id "$VCN_ID" --is-enabled true --display-name "cis-igw-$SUFFIX" --wait-for-state AVAILABLE)"
IGW_ID="$(jq -r '.data.id' <<<"$IGW")"
jq -n --arg id "$IGW_ID" '[{"destination":"0.0.0.0/0","destinationType":"CIDR_BLOCK","networkEntityId":$id}]' > "$TMP/routes.json"
oci network route-table update --rt-id "$RT_ID" --route-rules "file://$TMP/routes.json" --force >/dev/null
jq -n --arg ssh "$IP/32" '[
 {"protocol":"6","source":$ssh,"sourceType":"CIDR_BLOCK","tcpOptions":{"destinationPortRange":{"min":22,"max":22}}},
 {"protocol":"6","source":"0.0.0.0/0","sourceType":"CIDR_BLOCK","tcpOptions":{"destinationPortRange":{"min":80,"max":80}}},
 {"protocol":"6","source":"0.0.0.0/0","sourceType":"CIDR_BLOCK","tcpOptions":{"destinationPortRange":{"min":443,"max":443}}}
]' > "$TMP/ingress.json"
jq -n '[{"destination":"0.0.0.0/0","destinationType":"CIDR_BLOCK","protocol":"all"}]' > "$TMP/egress.json"
oci network security-list update --security-list-id "$SL_ID" --ingress-security-rules "file://$TMP/ingress.json" --egress-security-rules "file://$TMP/egress.json" --force >/dev/null
SUBNET="$(oci network subnet create -c "$TENANCY" --vcn-id "$VCN_ID" --cidr-block 10.0.1.0/24 --display-name "cis-subnet-$SUFFIX" --dns-label "app$SUFFIX" --prohibit-public-ip-on-vnic false --wait-for-state AVAILABLE)"
SUBNET_ID="$(jq -r '.data.id' <<<"$SUBNET")"

cat > "$TMP/cloud-init.yaml" <<'CLOUD'
#cloud-config
package_update: true
packages: [docker.io, docker-compose-v2, git, curl]
runcmd:
  - [systemctl, enable, --now, docker]
  - [usermod, -aG, docker, ubuntu]
CLOUD
echo "Launching VM.Standard.A1.Flex: 2 OCPU, 12 GB RAM, 100 GB boot volume..."
INSTANCE="$(oci compute instance launch --availability-domain "$AD" -c "$TENANCY" --display-name "code-intelligence-studio-$SUFFIX" --shape VM.Standard.A1.Flex --shape-config '{"ocpus":2,"memoryInGBs":12}' --subnet-id "$SUBNET_ID" --assign-public-ip true --source-details "{\"sourceType\":\"image\",\"imageId\":\"$IMAGE\",\"bootVolumeSizeInGBs\":100}" --ssh-authorized-keys-file "$KEY.pub" --user-data-file "$TMP/cloud-init.yaml" --wait-for-state RUNNING --max-wait-seconds 1800)"
INSTANCE_ID="$(jq -r '.data.id' <<<"$INSTANCE")"
PUBLIC_IP="$(oci compute instance list-vnics --instance-id "$INSTANCE_ID" --query 'data[0]."public-ip"' --raw-output)"
[[ -n "$PUBLIC_IP" && "$PUBLIC_IP" != None ]] || fail "VM has no public IP. Instance: $INSTANCE_ID"
TARGET="ubuntu@$PUBLIC_IP"
ssh_run(){ ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 "$TARGET" "$@"; }
scp -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new "$KEY.pub" "$TARGET:/tmp/cis-authorized-key.pub" >/dev/null 2>&1 || true
echo "VM running at $PUBLIC_IP; waiting for Docker and SSH..."
READY=0
for N in $(seq 1 90); do
  if ssh_run 'sudo cloud-init status --wait >/dev/null 2>&1 && sudo systemctl is-active --quiet docker' >/dev/null 2>&1; then READY=1; break; fi
  sleep 10
done
[[ "$READY" -eq 1 ]] || fail "VM launched but cloud-init did not finish. Instance OCID: $INSTANCE_ID"

APP_PASSWORD="$(openssl rand -hex 18)"
APP_SECRET="$(openssl rand -hex 48)"
MCP_TOKEN="$(openssl rand -hex 48)"
ssh_run "git clone --depth 1 --branch '$BRANCH' '$REPO' /home/ubuntu/cis-repo"
ssh_run 'sudo mkdir -p /opt/cis && sudo chown ubuntu:ubuntu /opt/cis'
cat > "$TMP/app.env" <<EOF
APP_PASSWORD=$APP_PASSWORD
APP_SECRET=$APP_SECRET
MCP_ACCESS_TOKEN=$MCP_TOKEN
COOKIE_SECURE=1
CODE_INTELLIGENCE_DATA_DIR=/data
CODE_INTELLIGENCE_MEMORY_DB=/data/memory.sqlite3
EOF
cat > "$TMP/duckdns.env" <<EOF
SUBDOMAINS=$SUBDOMAIN
TOKEN=$DUCKDNS_TOKEN
LOG_FILE=false
EOF
cat > "$TMP/Caddyfile" <<EOF
$DOMAIN {
    encode zstd gzip
    reverse_proxy app:8080
}
EOF
cat > "$TMP/compose.yaml" <<'YAML'
services:
  app:
    build:
      context: "/home/ubuntu/cis-repo/Code Intelligence Studio"
    restart: unless-stopped
    env_file: /opt/cis/app.env
    volumes:
      - cis_data:/data
    expose: ["8080"]
  caddy:
    image: caddy:2
    restart: unless-stopped
    depends_on: [app]
    ports: ["80:80", "443:443"]
    volumes:
      - /opt/cis/Caddyfile:/etc/caddy/Caddyfile:ro
      - caddy_data:/data
      - caddy_config:/config
  duckdns:
    image: lscr.io/linuxserver/duckdns:latest
    restart: unless-stopped
    env_file: [/opt/cis/duckdns.env]
    environment: [PUID=1000, PGID=1000, TZ=Etc/UTC]
volumes:
  cis_data:
  caddy_data:
  caddy_config:
YAML
scp -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new "$TMP/app.env" "$TMP/duckdns.env" "$TMP/Caddyfile" "$TMP/compose.yaml" "$TARGET:/tmp/"
ssh_run 'sudo install -o root -g root -m 600 /tmp/app.env /opt/cis/app.env && sudo install -o root -g root -m 600 /tmp/duckdns.env /opt/cis/duckdns.env && sudo install -o root -g root -m 644 /tmp/Caddyfile /opt/cis/Caddyfile && sudo install -o root -g root -m 644 /tmp/compose.yaml /opt/cis/compose.yaml && cd /opt/cis && sudo docker compose -f compose.yaml up -d --build'
URL="https://$DOMAIN"
echo "Waiting for HTTPS certificate and app health..."
HEALTHY=0
for N in $(seq 1 120); do
  if curl -fsS --max-time 12 "$URL/api/health" -o "$TMP/health.json" 2>/dev/null && jq -e '.status=="ok" and .configured==true' "$TMP/health.json" >/dev/null 2>&1; then HEALTHY=1; break; fi
  sleep 5
done
[[ "$HEALTHY" -eq 1 ]] || fail "Deploy started but health check failed. Check DNS, then SSH to $TARGET and inspect docker compose logs."
cat > "$HOME/cis-install-details.txt" <<EOF
Code Intelligence Studio
URL: $URL
App password: $APP_PASSWORD
MCP bearer token: $MCP_TOKEN
Public IP: $PUBLIC_IP
Instance OCID: $INSTANCE_ID
SSH key: $KEY
SSH command: ssh -i "$KEY" $TARGET
EOF
chmod 600 "$HOME/cis-install-details.txt"
printf '\nONLINE: %s\nPassword: %s\nMCP token: %s\nPublic IP: %s\nCredentials saved to %s\n' "$URL" "$APP_PASSWORD" "$MCP_TOKEN" "$PUBLIC_IP" "$HOME/cis-install-details.txt"
echo "Android: open the URL in Chrome and choose Install app. Your Windows PC is not needed after setup."
echo "SSH access is restricted to the Cloud Shell IP $IP/32."
