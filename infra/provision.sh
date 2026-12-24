#!/usr/bin/env bash
# Takes a fresh Contabo VPS with Ubuntu 26.04 to the running production stack (F05-T03; LLD "Where each fact
# lives", VPS provisioning). Idempotent: run it again any time, and each step leaves alone what is already right.
#
#   sudo /opt/zorzo-api/infra/provision.sh
#
# Phase one (no infra/.env yet): packages, Docker, the user `zorzo`, SSH, the firewall, the swap file; then it
# prints the next owner step and exits 0. Phase two (infra/.env written): the stack is built and started and the
# systemd units installed. Commands and owner steps: infra/AGENTS.md, "Provisioning".
set -euo pipefail

REPO_DIR=/opt/zorzo-api
COMPOSE_PATH="$REPO_DIR/infra/compose.production.yaml"
ENV_FILE="$REPO_DIR/infra/.env"
UNITS_DIR="$REPO_DIR/infra/systemd"
SYSTEMD_DIR=/etc/systemd/system
OPERATOR=zorzo
UBUNTU_VERSION=26.04
SSHD_DROP_IN=/etc/ssh/sshd_config.d/00-zorzo.conf
DOCKER_KEYRING=/etc/apt/keyrings/docker.asc
DOCKER_SOURCES=/etc/apt/sources.list.d/docker.sources
DOCKER_DAEMON_JSON=/etc/docker/daemon.json
DOCKER_GPG_URL=https://download.docker.com/linux/ubuntu/gpg
# Docker's release signing key, as Docker's install docs publish it.
DOCKER_GPG_FINGERPRINT=9DC858229FC7DD38854AE2D88D81803C0EBFCD88
AUTO_UPGRADES=/etc/apt/apt.conf.d/20auto-upgrades
# Installed but not enabled until launch: an eval run spends on the paid entries with no visitor to protect yet.
# The nightly run (owner's decision, 2026-12-08) and the weekly full run (2026-12-24, F05-T31). F05-T05 enables
# them at launch and removes this exception.
TIMERS_NOT_ENABLED=(zorzo-nightly-eval.timer zorzo-weekly-eval.timer)
OLLAMA_WAIT_S=60 # how long the new ollama container may take to answer before the pull

step() { printf '\n==> %s\n' "$*"; }
die() {
	printf 'provision: %s\n' "$*" >&2
	exit 1
}

# Writes `content` to `path` with `mode` only when it differs, and sets `wrote` to say whether it did. It
# always succeeds on its own terms, so `set -e` still stops the script on a failed write.
wrote=false
write_file() {
	local path=$1 mode=$2 content=$3
	wrote=false
	if [[ ! -f $path ]] || [[ "$(cat "$path")" != "$content" ]]; then
		install -d -m 0755 "$(dirname "$path")"
		printf '%s\n' "$content" >"$path"
		wrote=true
	fi
	chmod "$mode" "$path"
}

compose() { docker compose -f "$COMPOSE_PATH" "$@"; }

# 1. Where it runs.
step "Checking the machine"
[[ $EUID -eq 0 ]] || die "run as root: sudo $REPO_DIR/infra/provision.sh"
# shellcheck source=/dev/null
. /etc/os-release
[[ ${ID:-} == ubuntu && ${VERSION_ID:-} == "$UBUNTU_VERSION" ]] ||
	die "needs Ubuntu $UBUNTU_VERSION, found ${PRETTY_NAME:-unknown}"
script_repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
[[ $script_repo == "$REPO_DIR" ]] || die "run the checkout at $REPO_DIR, not $script_repo"
cd "$REPO_DIR"

# 2. Packages, with security updates applied unattended.
step "Packages"
export DEBIAN_FRONTEND=noninteractive
apt_options=(-y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold)
apt-get update
apt-get "${apt_options[@]}" upgrade
apt-get "${apt_options[@]}" install ca-certificates curl git gnupg ufw unattended-upgrades
write_file "$AUTO_UPGRADES" 0644 'APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";'

# 3. Docker from Docker's own apt repository (not get.docker.com, which Docker's docs keep out of production),
# logging to journald, whose size cap keeps the disk from filling.
step "Docker"
key_fingerprint() { gpg --show-keys --with-colons "$1" | awk -F: '$1 == "fpr" { print $10; exit }'; }
key_changed=false
if [[ ! -f $DOCKER_KEYRING || "$(key_fingerprint "$DOCKER_KEYRING")" != "$DOCKER_GPG_FINGERPRINT" ]]; then
	key_download=$(mktemp)
	trap 'rm -f "$key_download"' EXIT
	curl -fsSL "$DOCKER_GPG_URL" -o "$key_download"
	fingerprint=$(key_fingerprint "$key_download")
	[[ $fingerprint == "$DOCKER_GPG_FINGERPRINT" ]] ||
		die "Docker's signing key has fingerprint $fingerprint, expected $DOCKER_GPG_FINGERPRINT"
	install -d -m 0755 "$(dirname "$DOCKER_KEYRING")"
	install -m 0644 "$key_download" "$DOCKER_KEYRING"
	key_changed=true
fi
write_file "$DOCKER_SOURCES" 0644 "Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Signed-By: $DOCKER_KEYRING"
# On a re-run with the key and the source unchanged, step 2's update already read Docker's repository.
if [[ $key_changed == true || $wrote == true ]]; then
	apt-get update
fi
# buildx too: `docker compose build` builds through it.
apt-get "${apt_options[@]}" install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
write_file "$DOCKER_DAEMON_JSON" 0644 '{ "log-driver": "journald" }'
if [[ $wrote == true ]]; then
	systemctl restart docker
fi
systemctl enable --now docker

# 4. The operator. The `docker` group is root on the machine, accepted: there is one operator.
step "The user $OPERATOR"
if id "$OPERATOR" >/dev/null 2>&1; then
	usermod --append --groups docker,sudo "$OPERATOR"
else
	useradd --create-home --shell /bin/bash --groups docker,sudo "$OPERATOR"
fi
operator_home=$(getent passwd "$OPERATOR" | cut -d: -f6)
operator_keys="$operator_home/.ssh/authorized_keys"
if [[ ! -s $operator_keys && -s /root/.ssh/authorized_keys ]]; then
	install -d -m 0700 -o "$OPERATOR" -g "$OPERATOR" "$operator_home/.ssh"
	install -m 0600 -o "$OPERATOR" -g "$OPERATOR" /root/.ssh/authorized_keys "$operator_keys"
	echo "Gave $OPERATOR root's authorized_keys."
fi
# `passwd -S` reports P for a usable password, L (locked) or NP (none) otherwise.
if [[ $(passwd -S "$OPERATOR" | awk '{ print $2 }') != P ]]; then
	[[ -t 0 ]] || die "$OPERATOR has no sudo password: run the script in a terminal to set it"
	echo "Set $OPERATOR's sudo password:"
	passwd "$OPERATOR"
fi
# Without a key, the SSH step below would lock the operator out.
[[ -s $operator_keys ]] || die "$OPERATOR has no SSH key in $operator_keys; add one and run again"

# 5. SSH: keys only, no root. `00-` because sshd keeps the first value it reads, and cloud images ship a later
# file that turns passwords on.
step "SSH"
write_file "$SSHD_DROP_IN" 0644 'PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AuthenticationMethods publickey'
install -d -m 0755 /run/sshd # sshd -t and -T need it, and a socket-activated sshd may not have made it yet
sshd -t
systemctl try-reload-or-restart ssh
effective=$(sshd -T)
for expected in "permitrootlogin no" "passwordauthentication no" "kbdinteractiveauthentication no" \
	"authenticationmethods publickey"; do
	grep -qxF "$expected" <<<"$effective" || die "sshd -T doesn't show '$expected'"
done

# 6. Firewall: SSH only, rate limited. IPv6 is covered by Ubuntu's default IPV6=yes; cloudflared's outbound
# QUIC needs no rule. Docker's published ports skip these rules, so the compose file publishes none but the
# admin's, on 127.0.0.1.
step "Firewall"
ufw default deny incoming
ufw default allow outgoing
ufw limit 22/tcp
ufw --force enable

# 7. Swap, so an eval run fits beside the running API (F05-T30): the file, its fstab line and vm.swappiness.
# In phase one, so on a fresh VPS it is on before phase two builds the images.
step "Swap"
"$REPO_DIR/infra/swap.sh"

# 8. The checkout and the env file.
step "The checkout and the env file"
chown -R "$OPERATOR:$OPERATOR" "$REPO_DIR"
if [[ ! -f $ENV_FILE ]]; then
	ufw status verbose
	cat <<EOF

Phase one is done. Next owner step (infra/AGENTS.md, "Provisioning"): write $ENV_FILE from
infra/.env.production.example, append the Tunnel token, then run again: sudo $REPO_DIR/infra/provision.sh
EOF
	exit 0
fi
chown "$OPERATOR:$OPERATOR" "$ENV_FILE"
chmod 0600 "$ENV_FILE"
compose config -q

# 9. The stack, and the embedding model inside Ollama (the tag compose gives it, EMBED_MODEL_TAG).
step "The stack"
compose build
compose up -d
for ((waited = 0; ; waited++)); do
	compose exec -T ollama ollama list >/dev/null 2>&1 && break
	((waited < OLLAMA_WAIT_S)) || die "ollama didn't answer within ${OLLAMA_WAIT_S}s"
	sleep 1
done
# shellcheck disable=SC2016 # expanded by the container's shell
compose exec -T ollama sh -c \
	'ollama list | awk "NR > 1 { print \$1 }" | grep -qxF "$EMBED_MODEL_TAG" || ollama pull "$EMBED_MODEL_TAG"'

# 10. The units: every service and timer in infra/systemd/, each service with its COMPOSE_FILE drop-in. A
# zorzo-* unit the folder no longer holds is disabled and removed. Later tasks add units to the folder only.
step "The systemd units"
shopt -s nullglob
for unit in "$UNITS_DIR"/*.service "$UNITS_DIR"/*.timer; do
	name=$(basename "$unit")
	install -m 0644 "$unit" "$SYSTEMD_DIR/$name"
	if [[ $name == *.service ]]; then
		write_file "$SYSTEMD_DIR/$name.d/compose.conf" 0644 "[Service]
Environment=COMPOSE_FILE=$COMPOSE_PATH"
	fi
done
for installed in "$SYSTEMD_DIR"/zorzo-*.service "$SYSTEMD_DIR"/zorzo-*.timer; do
	name=$(basename "$installed")
	if [[ ! -f $UNITS_DIR/$name ]]; then
		systemctl disable --now "$name"
		rm -f "$installed"
		rm -rf "$SYSTEMD_DIR/$name.d"
		echo "Removed $name, which infra/systemd/ no longer holds."
	fi
done
systemctl daemon-reload
for timer in "$UNITS_DIR"/*.timer; do
	name=$(basename "$timer")
	if [[ " ${TIMERS_NOT_ENABLED[*]} " == *" $name "* ]]; then
		echo "Left $name installed but not enabled (until launch, F05-T05)."
		continue
	fi
	systemctl enable --now "$name"
done
shopt -u nullglob

# 11. The summary.
step "Summary"
ufw status verbose
compose ps
systemctl list-timers 'zorzo-*'
for name in "${TIMERS_NOT_ENABLED[@]}"; do
	echo "$name: $(systemctl is-enabled "$name" || true)"
done
free -m
swapon --show
sysctl vm.swappiness
