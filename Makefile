-include .env
export

LAB_REPO_DIR ?= $(abspath $(CURDIR))
LAB_DATA_DIR ?= $(HOME)/Documents/Lab
export LAB_REPO_DIR
export LAB_DATA_DIR

.PHONY: check exec probe lab-status lab-profiles

check:
	pre-commit run --all-files

exec:
	@test -n "$(SCRIPT)" || (echo "Error: SCRIPT is required" && exit 1)
	@test -n "$(PHASE)"  || (echo "Error: PHASE is required" && exit 1)
	@test -n "$(SLICE)"  || (echo "Error: SLICE is required" && exit 1)
	./scripts/run-logged.sh "$(PHASE)" "$(SLICE)" "$(SCRIPT)" $(ARGS)

probe:
	./scripts/run-logged.sh "Phase-0" "Bootstrap" "./scripts/preflight-probe.sh"

lab-status:
	./scripts/labctl status

lab-profiles:
	./scripts/labctl profiles
