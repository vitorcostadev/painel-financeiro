#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
CERT_DIR="$PROJECT_DIR/certs/mysql"
SYSTEM_CERT_DIR="/etc/mysql/certs"
MYSQL_CONFIG="/etc/mysql/mysql.conf.d/painel-financeiro-ssl.cnf"
MYSQL_CONFIG_TMP="$(mktemp)"
trap 'rm -f "$MYSQL_CONFIG_TMP"' EXIT

for cert_file in ca.pem server-cert.pem server-key.pem; do
    if [[ ! -r "$CERT_DIR/$cert_file" ]]; then
        printf 'Certificate file not found or unreadable: %s\n' "$CERT_DIR/$cert_file" >&2
        exit 1
    fi
done

openssl verify -CAfile "$CERT_DIR/ca.pem" "$CERT_DIR/server-cert.pem"

cat > "$MYSQL_CONFIG_TMP" <<'CONFIG'
[mysqld]
ssl_ca=/etc/mysql/certs/ca.pem
ssl_cert=/etc/mysql/certs/server-cert.pem
ssl_key=/etc/mysql/certs/server-key.pem
CONFIG

sudo install -d -o root -g mysql -m 750 "$SYSTEM_CERT_DIR"
sudo install -o root -g mysql -m 644 "$CERT_DIR/ca.pem" "$SYSTEM_CERT_DIR/ca.pem"
sudo install -o root -g mysql -m 644 "$CERT_DIR/server-cert.pem" "$SYSTEM_CERT_DIR/server-cert.pem"
sudo install -o mysql -g mysql -m 640 "$CERT_DIR/server-key.pem" "$SYSTEM_CERT_DIR/server-key.pem"
sudo install -o root -g root -m 644 "$MYSQL_CONFIG_TMP" "$MYSQL_CONFIG"
sudo mysqld --validate-config
sudo systemctl restart mysql
sudo systemctl is-active --quiet mysql
printf 'MySQL restarted with TLS certificates from %s\n' "$SYSTEM_CERT_DIR"
