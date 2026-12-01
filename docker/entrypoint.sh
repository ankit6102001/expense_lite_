#!/usr/bin/env bash
set -e

WORKSPACE_DIR="/home/frappe/bench-workspace"

if [ "$(id -u)" -eq 0 ]; then
  mkdir -p "$WORKSPACE_DIR"
  if [ "$(stat -c '%u' "$WORKSPACE_DIR")" != "1000" ]; then
    chown -R frappe:frappe "$WORKSPACE_DIR"
  fi
  exec su -s /bin/bash frappe -c "PYTHON_VERSION=${PYTHON_VERSION:-3.12.16} NODE_VERSION=${NODE_VERSION:-22} bash /workspace/expense_lite/docker/entrypoint.sh"
fi

export PYENV_ROOT="/home/frappe/.pyenv"
export PATH="$PYENV_ROOT/bin:/home/frappe/.local/bin:$PATH"
eval "$(pyenv init -)"
pyenv shell "${PYTHON_VERSION:-3.12.16}"

export NVM_DIR="/home/frappe/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
nvm use "${NODE_VERSION:-22}"

BENCH_DIR="$WORKSPACE_DIR/frappe-bench"
SITE_NAME="expense.localhost"

echo "Waiting for MariaDB..."
until python3 -c "import socket; s = socket.create_connection(('mariadb', 3306), 2); s.close()" 2>/dev/null; do
  sleep 2
done

if [ ! -f "$BENCH_DIR/sites/common_site_config.json" ]; then
  echo "Initializing Frappe v15 bench in $BENCH_DIR..."
  rm -rf "$BENCH_DIR"
  cd "$WORKSPACE_DIR"
  bench init --skip-redis-config-generation --frappe-branch version-15 --python "$(which python3)" frappe-bench
fi

cd "$BENCH_DIR"
bench set-config -g db_host mariadb
bench set-config -g db_port 3306
bench set-config -g redis_cache "redis://redis-cache:6379"
bench set-config -g redis_queue "redis://redis-queue:6379"
bench set-config -g redis_socketio "redis://redis-queue:6379"

# Remove redis entries from Procfile since Redis runs in dedicated containers
sed -i '/^redis_/d' "$BENCH_DIR/Procfile"

# Link local expense_lite app and install in editable mode
ln -sfn /workspace/expense_lite "$BENCH_DIR/apps/expense_lite"
"$BENCH_DIR/env/bin/python" -c "import flit_core" 2>/dev/null || "$BENCH_DIR/env/bin/pip" install --quiet flit_core
"$BENCH_DIR/env/bin/pip" install --quiet --no-build-isolation --no-deps -e "$BENCH_DIR/apps/expense_lite"

# Ensure apps.txt has clean newline-separated entries
printf "frappe\nexpense_lite\n" > "$BENCH_DIR/sites/apps.txt"

# Disable SSL requirement in MariaDB CLI client when talking to local MariaDB container
cat <<'EOF' > /home/frappe/.my.cnf
[client]
skip-ssl
EOF

if ! bench --site "$SITE_NAME" list-apps 2>/dev/null | grep -qx "expense_lite"; then
  rm -rf "$BENCH_DIR/sites/$SITE_NAME"
  echo "Creating site $SITE_NAME..."
  bench new-site "$SITE_NAME" \
    --mariadb-root-password root \
    --admin-password admin \
    --mariadb-user-host-login-scope='%' \
    --force

  bench --site "$SITE_NAME" install-app expense_lite
  bench use "$SITE_NAME"
  bench --site "$SITE_NAME" set-config developer_mode 1
else
  bench --site "$SITE_NAME" migrate
fi

echo "Starting Frappe bench on http://localhost:8080 ..."
exec bench start
