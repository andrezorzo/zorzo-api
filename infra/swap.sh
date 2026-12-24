#!/usr/bin/env bash
# The VPS's swap file and vm.swappiness, so an eval run fits beside the running API (F05-T30; LLD section 9,
# SWAP_SIZE and VM_SWAPPINESS). Run as root by provision.sh's "Swap" step, with no arguments.
set -euo pipefail

SWAP_FILE=${SWAP_FILE:-/swap.img}
SWAP_SIZE_BYTES=${SWAP_SIZE_BYTES:-$((4 * 1024 * 1024 * 1024))} # 4 GiB, SWAP_SIZE
FSTAB=${FSTAB:-/etc/fstab}
SYSCTL_FILE=${SYSCTL_FILE:-/etc/sysctl.d/90-zorzo-swap.conf}
SWAPPINESS=10 # VM_SWAPPINESS

FSTAB_LINE="$SWAP_FILE none swap sw 0 0"
SYSCTL_CONTENT="vm.swappiness = $SWAPPINESS"

die() {
	printf 'swap: %s\n' "$*" >&2
	exit 1
}

# A here-string, not a pipe: under pipefail, `grep -q` closing the pipe early could fail swapon with SIGPIPE.
is_active() { grep -qxF "$SWAP_FILE" <<<"$(swapon --show=NAME --noheadings)"; }

active=false
if is_active; then
	active=true
fi
if [[ $active == true && -f $SWAP_FILE ]] && [[ $(stat -c %s "$SWAP_FILE") == "$SWAP_SIZE_BYTES" ]]; then
	echo "Swap file $SWAP_FILE: already on at $SWAP_SIZE_BYTES bytes."
else
	if [[ $active == true ]]; then
		swapoff "$SWAP_FILE" ||
			die "can't turn $SWAP_FILE off: not enough free memory to take its pages back; run again when no eval run is running"
	fi
	rm -f "$SWAP_FILE"
	mkswap --file --size "$SWAP_SIZE_BYTES" "$SWAP_FILE"
	swapon "$SWAP_FILE"
	echo "Swap file $SWAP_FILE: made at $SWAP_SIZE_BYTES bytes and turned on."
fi

# Exactly one line whose first field is the file, in place of the first such line or appended; every other line
# keeps its bytes. Written beside fstab and moved over it, so a failed write never leaves a cut fstab.
fstab_new=$(mktemp "$FSTAB.XXXXXX")
trap 'rm -f "$fstab_new"' EXIT
FILE=$SWAP_FILE LINE=$FSTAB_LINE awk '
	$1 == ENVIRON["FILE"] { if (!done) print ENVIRON["LINE"]; done = 1; next }
	{ print }
	END { if (!done) print ENVIRON["LINE"] }
' "$FSTAB" >"$fstab_new"
if cmp -s "$fstab_new" "$FSTAB"; then
	echo "$FSTAB: already has the swap line."
else
	chmod 0644 "$fstab_new"
	mv "$fstab_new" "$FSTAB"
	echo "$FSTAB: wrote the swap line."
fi

if [[ -f $SYSCTL_FILE && "$(cat "$SYSCTL_FILE")" == "$SYSCTL_CONTENT" ]]; then
	echo "$SYSCTL_FILE: already right."
else
	install -d -m 0755 "$(dirname "$SYSCTL_FILE")"
	printf '%s\n' "$SYSCTL_CONTENT" >"$SYSCTL_FILE"
	echo "$SYSCTL_FILE: written."
fi
if [[ $(sysctl -n vm.swappiness) == "$SWAPPINESS" ]]; then
	echo "vm.swappiness: already $SWAPPINESS."
else
	sysctl -p "$SYSCTL_FILE"
	running=$(sysctl -n vm.swappiness)
	[[ $running == "$SWAPPINESS" ]] || die "vm.swappiness is $running after loading $SYSCTL_FILE, expected $SWAPPINESS"
fi
