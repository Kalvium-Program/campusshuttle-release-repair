# CampusShuttle Release Repair

**Cloud Computing end-semester practical · 40 marks · 5 tasks**

CampusShuttle shows students when their buses will arrive. Before the next release, five checks fail: the local health check returns misleading results, trip exports are not covered by the right retention policy, the Terraform deployment name ignores its input, the Kubernetes rollout is unreliable, and the service report miscounts bad requests.

Repair the supplied files and verify each fix. The tasks are independent; a failed task does not block the others.

## Before the timer

1. Open [the starter repository](https://github.com/Kalvium-Program/campusshuttle-release-repair) and select **Fork**. Clone your fork, replacing `YOUR-USERNAME` with your GitHub username.

   ```bash
   git clone https://github.com/YOUR-USERNAME/campusshuttle-release-repair.git
   cd campusshuttle-release-repair
   git switch -c fix/release-repair
   ```

2. Use a Linux lab machine, macOS, or WSL2. Have Git, Bash, curl, Python 3.12, Terraform 1.9 or later (1.x), Docker running without `sudo`, kind 0.27.x, and kubectl 1.32.x available. Allow 2 CPUs, 4 GB RAM and 10 GB free disk for Docker. Internet is needed to fork and fetch the lab images before timing. No cloud account, registry login, or Python packages are needed.

3. From the repository root, run:

   ```bash
   bash scripts/prepare-lab.sh
   source .lab/env.sh
   ```

   Start the timer only after `SETUP READY` appears. Source `.lab/env.sh` again if you open a new terminal. The setup builds and loads the supplied images and starts a disposable Kubernetes cluster. It does not repair the starter files. If setup fails, do not start the timer until the lab works. Checkers for Tasks 1, 2, 3 and 5 do not need the cluster.

## Tasks

Edit only the file named in each task. Do not change the application, supplied fixtures, helper scripts, or tests. Run all checks from the repository root.

### Task 1 — Fix the local health check (6 marks)

Edit `scripts/health-check.sh`. It receives a base URL as its first argument. Query `/health` and return exit code zero only for HTTP 200; an unhealthy response or unreachable endpoint must return nonzero. Keep requests bounded so a failure cannot hang the check.

**Verify:** `python3 scripts/check.py 1`

### Task 2 — Fix the storage lifecycle policy (6 marks)

Edit `storage/lifecycle.json`. Trip exports are stored under the exact, case-sensitive object-name prefix `exports/`. Make objects under that prefix eligible for deletion at age 30 days or older. Objects outside the prefix and younger exports must remain unaffected. Use the Cloud Storage lifecycle rule format. The check simulates eligibility locally and does not delete objects.

**Verify:** `python3 scripts/check.py 2`

### Task 3 — Pass the environment into Terraform (6 marks)

Edit `infra/main.tf` only. The root variable `environment` must flow into the supplied child module so its output uses the format `campusshuttle-<environment>`. Keep the supplied module source and output wiring. This exercise uses Terraform without cloud providers; it creates no cloud resources.

**Verify:** `python3 scripts/check.py 3`

### Task 4 — Keep the API available during a rollout (11 marks)

Edit `k8s/deployment.yaml` only. Fix readiness so it checks `/health` on the actual application port, 8080. Configure the rolling update so no replica is taken out of service before its replacement is ready, and allow at most one extra replica during the rollout. Keep the supplied image reference, replica count, Service, and labels. The checker starts from the supplied stable version and updates to the new preloaded version; do not edit the image tag yourself.

**Verify:** `python3 scripts/check.py 4`

### Task 5 — Fix the reliability calculation (11 marks)

Edit `ops/reliability.py` only. Count only records whose `path` is `/arrivals`. A good request returns HTTP 200 in **less than 500 ms** and did not time out. A timeout, non-200 response, or response at or above 500 ms is a bad request. Each record has `path`, `status`, `latency_ms`, and `timed_out` fields. Status and latency can be missing values (`None` in Python) on a timeout.

The function receives a success-rate target as a fraction strictly between 0 and 1. Return total and good request counts, plus the observed success rate and error-budget usage as fractions, without rounding. Error-budget usage is the observed bad-request fraction divided by the allowed bad-request fraction (`1 - target`). When there are no matching requests, return zero counts and `None` for both fractions. Preserve the function signature and result keys.

**Verify:** `python3 scripts/check.py 5`

## Submission

Upload **one PDF smaller than 2 MB** with **exactly five genuine screenshots**. Label them **Task 1** through **Task 5** in order. Each screenshot must show both your changed lines (editor or `git diff`) and real checker output. Use a readable font and crop unused screen space. For Task 4, include the rollout summary, version response, and request sample result; for Task 5, include the edge-case results. If a check still fails, show the actual output so your progress can be assessed. No written answers, separate report, repository link, or pull request are required.
