#!/bin/bash
set -euo pipefail

MOUNTED_KEY="/home/node/.ssh/github_container"
SSH_KEYS_DIR="/home/node/.ssh-keys"
USABLE_KEY="$SSH_KEYS_DIR/github_container"
SSH_CONFIG="/home/node/.ssh-keys/config"

# Skip if key wasn't mounted
if [ ! -f "$MOUNTED_KEY" ]; then
    echo "SSH key not found at $MOUNTED_KEY — skipping SSH setup"
    exit 0
fi

mkdir -p "$SSH_KEYS_DIR"
chmod 700 "$SSH_KEYS_DIR"

# Bind-mounted files are read-only and owned by root; copy to a writable location with correct perms
cp "$MOUNTED_KEY" "$USABLE_KEY"
chmod 600 "$USABLE_KEY"

# Write SSH config for GitHub
cat > "$SSH_CONFIG" <<'EOF'
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh-keys/github_container
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
    UserKnownHostsFile ~/.ssh-keys/known_hosts
EOF
chmod 600 "$SSH_CONFIG"

# Point SSH to our config file via environment (added to .zshrc and .bashrc)
EXPORT_SSH='export GIT_SSH_COMMAND="ssh -F /home/node/.ssh-keys/config"'
EXPORT_GIT='export GIT_CONFIG_GLOBAL=/home/node/.gitconfig-local'
for RC in /home/node/.zshrc /home/node/.bashrc; do
    grep -qxF "$EXPORT_SSH" "$RC" 2>/dev/null || echo "$EXPORT_SSH" >> "$RC"
    grep -qxF "$EXPORT_GIT" "$RC" 2>/dev/null || echo "$EXPORT_GIT" >> "$RC"
done

# Set up writable git config with safe.directory for the workspace
git config --file /home/node/.gitconfig-local --add safe.directory /workspace

# Verify the key loads
if ssh-keygen -l -f "$USABLE_KEY" > /dev/null 2>&1; then
    echo "SSH key loaded successfully"
else
    echo "ERROR: SSH key at $USABLE_KEY appears invalid"
    exit 1
fi

# Test GitHub SSH connectivity (non-fatal — informational only)
echo "Testing GitHub SSH connectivity..."
result=$(ssh -F "$SSH_CONFIG" -T git@github.com -o ConnectTimeout=5 2>&1 || true)
if echo "$result" | grep -q "successfully authenticated"; then
    echo "GitHub SSH authentication successful"
else
    echo "GitHub SSH test result: $result"
fi
