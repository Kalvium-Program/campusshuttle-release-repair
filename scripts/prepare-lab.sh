#!/usr/bin/env bash
set -euo pipefail
cd -P "$(dirname "$0")/.."

fail() { printf 'SETUP FAILED: %s\n' "$*" >&2; exit 1; }
for cmd in bash git curl python3 terraform docker kind kubectl; do
  command -v "$cmd" >/dev/null || fail "Install $cmd before starting."
done
python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))' || fail 'Use Python 3.12 or newer.'
version=$(terraform version -json | python3 -c 'import json,sys; print(json.load(sys.stdin)["terraform_version"])')
[[ "$version" =~ ^1\.([0-9]+)\. ]] && [[ "${BASH_REMATCH[1]}" -ge 9 ]] || fail 'Use Terraform 1.9 or newer (1.x).'
docker info >/dev/null 2>&1 || fail 'Start Docker and check that docker info works without sudo.'

mkdir -p .lab
[[ ! -e .lab/env.sh ]] || fail 'This checkout is already prepared. Source .lab/env.sh.'
cluster="campusshuttle-$(python3 -c 'import secrets; print(secrets.token_hex(4))')"
export KIND_EXPERIMENTAL_PROVIDER=docker
# Clean up only the disposable cluster from this attempt if setup fails.
trap 'kind delete cluster --name "$cluster" --kubeconfig "$PWD/.lab/kubeconfig" >/dev/null 2>&1 || true' EXIT
kind create cluster --name "$cluster" --image kindest/node:v1.32.2 \
  --kubeconfig "$PWD/.lab/kubeconfig" --wait 180s
chmod 600 .lab/kubeconfig
for version in 1.0 2.0; do
  docker build --build-arg "APP_VERSION=$version" --tag "campusshuttle-api:$version" app
  kind load docker-image --name "$cluster" "campusshuttle-api:$version"
done
kubectl --kubeconfig "$PWD/.lab/kubeconfig" wait --for=condition=Ready nodes --all --timeout=90s
terraform -chdir=infra init -backend=false -input=false -no-color
printf 'export KUBECONFIG=%q\nexport CAMPUSSHUTTLE_CONTEXT=%q\nexport CAMPUSSHUTTLE_ROOT=%q\n' \
  "$PWD/.lab/kubeconfig" "kind-$cluster" "$PWD" > .lab/env.sh
trap - EXIT
printf '\nSETUP READY\nRun: source .lab/env.sh\n'
