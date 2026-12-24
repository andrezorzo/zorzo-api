#!/usr/bin/env bash
# The VPS's swap file and vm.swappiness, so an eval run fits beside the running API (F05-T30; LLD section 9,
# SWAP_SIZE and VM_SWAPPINESS). Run as root by provision.sh's "Swap" step, with no arguments.
set -euo pipefail

SWAP_FILE=${SWAP_FILE:-/swap.img}
SWAP_SIZE_BYTES=${SWAP_SIZE_BYTES:-$((4 * 1024 * 1024 * 1024))} # 4 GiB, SWAP_SIZE
FSTAB=${FSTAB:-/etc/fstab}
SYSCTL_FILE=${SYSCTL_FILE:-/etc/sysctl.d/90-zorzo-swap.conf}
PROC_SWAPS=${PROC_SWAPS:-/proc/swaps}
PROC_MEMINFO=${PROC_MEMINFO:-/proc/meminfo}
SWAPPINESS=10 # VM_SWAPPINESS
SWAPOFF_HEADROOM_KIB=$((1024 * 1024)) # 1 GiB left free after swapoff, SWAPOFF_HEADROOM

FSTAB_LINE="$SWAP_FILE none swap sw 0 0"
SWAPOFF_REFUSED="can't turn $SWAP_FILE off: not enough free memory to take its pages back; run again when no eval run is running"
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
		# On Ubuntu's overcommit mode 0, swapoff seldom fails for lack of memory: it takes the pages back and the
		# OOM killer makes room. So it runs only when the file's used pages fit in MemAvailable with
		# SWAPOFF_HEADROOM to spare, since MemAvailable is an estimate and the API needs room for a spike (LLD
		# section 9, SWAP_SIZE). All in KiB; a value that can't be read stops the run too.
		used_kib=$(FILE=$SWAP_FILE awk '$1 == ENVIRON["FILE"] { print $4 }' "$PROC_SWAPS")
		available_kib=$(awk '$1 == "MemAvailable:" { print $2 }' "$PROC_MEMINFO")
		[[ $used_kib =~ ^[0-9]+$ && $available_kib =~ ^[0-9]+$ ]] ||
			die "can't read $SWAP_FILE's used pages in $PROC_SWAPS or MemAvailable in $PROC_MEMINFO"
		((used_kib + SWAPOFF_HEADROOM_KIB <= available_kib)) || die "$SWAPOFF_REFUSED"
		swapoff "$SWAP_FILE" || die "$SWAPOFF_REFUSED"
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
