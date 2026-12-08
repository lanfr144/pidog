#!/usr/bin/env bash
# Why does the ssh connection to the PiDog fail? READ-ONLY: one SSH connection that runs `true` on the dog, nothing else.
#   ./scripts/ssh_debug.sh
# Settings come from .env (PIDOG_HOST, PIDOG_SSH_USER, PIDOG_SSH_KEY). The key is used, never printed. Everything printed goes
# through scripts/infra_guard.py --filter: addresses, accounts and keys of .env appear as ${NAME}, so the output can be pasted.
set -uo pipefail
set +x +v
cd "$(dirname "$0")/.."
PY=/usr/bin/python3
if [ -f .env ]; then set -a; . ./.env; set +a; fi

run() {
  echo "WARNING: this opens ONE ssh connection to the PiDog and runs 'true' (nothing else, no movement)."
  echo "== 1. settings (names only)"
  for n in PIDOG_HOST PIDOG_SSH_USER PIDOG_SSH_KEY; do if [ -n "${!n:-}" ]; then echo "$n: set"; else echo "$n: EMPTY in .env"; fi; done
  KEY="${PIDOG_SSH_KEY:-}"; KEY="${KEY/#\~/$HOME}"
  echo "== 2. key file"
  if [ -f "$KEY" ]; then
    mode="$(stat -c %a "$KEY")"
    echo "exists, mode $mode"
    case "$mode" in 600|400) ;; *) echo "!! mode must be 600: chmod 600 \"\$PIDOG_SSH_KEY\"" ;; esac
    case "$KEY" in /mnt/*) echo "!! the key is on the Windows disk: ssh refuses it (mode 777). Copy it to ~/.ssh in WSL and chmod 600" ;; esac
  else
    echo "NOT FOUND: the file named by PIDOG_SSH_KEY does not exist (check the path in .env)"
  fi
  echo "== 3. network"
  if ping -c 2 -W 2 "${PIDOG_HOST:-}" >/dev/null 2>&1; then echo "ping: answers"; else echo "ping: no answer (it may be blocked: not conclusive)"; fi
  if timeout 6 bash -c "exec 3<>/dev/tcp/${PIDOG_HOST:-x}/22" 2>/dev/null; then echo "port 22: OPEN"; else echo "port 22: NOT reachable (timeout or refused)"; fi
  if command -v ip >/dev/null 2>&1; then echo "route: $(ip route get "${PIDOG_HOST:-0.0.0.0}" 2>&1 | head -1)"; fi
  echo "== 4. ssh -vvv (the useful lines)"
  out="$(ssh -vvv -i "$KEY" -o BatchMode=yes -o ConnectTimeout=8 -o IdentitiesOnly=yes "${PIDOG_SSH_USER:-}@${PIDOG_HOST:-}" true 2>&1)"
  rc=$?
  echo "exit code: $rc"
  printf '%s\n' "$out" | grep -E "Connecting to|timed out|refused|reset|closed by|No route|unreachable|Permission denied|Host key|REMOTE HOST|UNPROTECTED|Authenticated|Offering public|Server accepts|no such identity|Could not resolve|bad permissions" | head -20
  echo "== 5. what it means"
  if [ "$rc" = 0 ]; then
    echo "OK: the connection works. If PIDOG_STATUS is 'unavailable', set it: scripts/pidog_status.sh set available"
  elif printf '%s' "$out" | grep -qiE "timed out|No route|unreachable"; then
    echo "NETWORK: the dog does not answer. Is it powered and booted (green LED)? On the same network as this PC (Wi-Fi of the classroom, not a guest or"
    echo "  VPN network)? Did its address change (DHCP)? Look at the router or ask the other student. Until it answers: scripts/pidog_status.sh set unavailable"
  elif printf '%s' "$out" | grep -qi "refused"; then
    echo "REFUSED: the dog answers but ssh is not running or is on another port (sudo systemctl status ssh, on the dog)."
  elif printf '%s' "$out" | grep -qiE "UNPROTECTED|bad permissions"; then
    echo "KEY PERMISSIONS: chmod 600 on the key, in ~/.ssh in WSL (not on /mnt/c)."
  elif printf '%s' "$out" | grep -qiE "REMOTE HOST|Host key verification"; then
    echo "HOST KEY CHANGED: the dog was reinstalled or the address belongs to another machine. If it is the dog: ssh-keygen -R \"\$PIDOG_HOST\""
  elif printf '%s' "$out" | grep -qi "Server accepts key" && printf '%s' "$out" | grep -qi "Permission denied"; then
    echo "PASSPHRASE: the dog knows the key, but ssh cannot unlock it here (BatchMode asks nothing). Load it once per terminal:"
    echo "  eval \"\$(ssh-agent -s)\" && ssh-add \"\$PIDOG_SSH_KEY\""
  elif printf '%s' "$out" | grep -qi "Permission denied"; then
    echo "KEY NOT ACCEPTED: the dog does not know this key or the user is wrong. The public key (.pub) must be in ~/.ssh/authorized_keys of the dog user."
  else
    echo "Unknown: paste this output (it is already free of addresses and keys)."
  fi
}
run 2>&1 | $PY scripts/infra_guard.py --filter
