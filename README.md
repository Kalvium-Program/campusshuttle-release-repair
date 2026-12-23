# CampusShuttle Release Repair

**Cloud Computing end-semester practical · 40 marks**

CampusShuttle shows students when their buses will arrive. Five checks failed during release testing. Repair the supplied files and verify each fix. The tasks are independent.

## Broken Repository

Open the [CampusShuttle repository](https://github.com/Kalvium-Program/campusshuttle-release-repair) and select **Fork**. Replace `YOUR-USERNAME` with your GitHub username, then clone your fork:

```bash
git clone https://github.com/YOUR-USERNAME/campusshuttle-release-repair.git
cd campusshuttle-release-repair
```

Run all commands from the repository root. Edit only the file named in each task. Leave the app, test data, and checkers unchanged.

## Task 1 — Fix the local health check (6 marks)

Edit `scripts/health-check.sh`. Use the supplied base URL to request `/health`. Return exit code zero only for HTTP 200. Other responses and connection failures must return nonzero. Set a request timeout.

**Check:** `python3 scripts/check.py 1`

## Task 2 — Fix the storage lifecycle rule (6 marks)

Edit `storage/lifecycle.json`. Make objects under the exact prefix `exports/` eligible for deletion at 30 days or older. Keep younger exports and objects outside that prefix unaffected. The check does not delete any files.

**Check:** `python3 scripts/check.py 2`

## Task 3 — Pass the environment into Terraform (6 marks)

Edit `infra/main.tf`. Pass the root `environment` variable to the supplied child module instead of using a fixed value. Keep the module source and output wiring so the result is `campusshuttle-<environment>`.

**Check:** `python3 scripts/check.py 3`

## Task 4 — Keep the API available during a rollout (11 marks)

Edit `k8s/deployment.yaml`. Set readiness to check `/health` on port `8080`. Keep the old replica available until its replacement is ready, and allow one extra replica during the rollout. Keep the image, replica count, and labels unchanged.

Run these commands for this task. Wait for `SETUP READY` after the first command. If you open a new terminal, run `source .lab/env.sh` again.

```bash
bash scripts/prepare-lab.sh
source .lab/env.sh
python3 scripts/check.py 4
```

## Task 5 — Fix the reliability calculation (11 marks)

Edit `ops/reliability.py`. Count only `/arrivals` requests. A request is good only if it did not time out, returned HTTP 200, and took **less than 500 ms**. A timeout may have no status or latency value.

Keep the function signature and result keys. Return total and good counts, success rate, and error-budget usage. Error-budget usage is the bad-request fraction divided by `1 - target`. Do not round. If no requests match, return zero counts and `None` for both fractions.

**Check:** `python3 scripts/check.py 5`

## Submission

Upload **one PDF under 2 MB** with **five readable screenshots**, one per task. Label them **Task 1** through **Task 5**. Each screenshot must show your changed lines and the actual checker output. For Task 4, make sure the rollout and Service request results are visible. No written report is required.
