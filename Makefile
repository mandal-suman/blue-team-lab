LAB_REPO_DIR ?= /home/suman/Documents/Projects/blue-team-lab
LAB_DATA_DIR ?= /home/suman/Documents/Lab
export LAB_REPO_DIR
export LAB_DATA_DIR

.PHONY: check exec probe

check:
	pre-commit run --all-files

exec:
	@test -n "$(SCRIPT)" || (echo "Error: SCRIPT is required" && exit 1)
	@test -n "$(PHASE)"  || (echo "Error: PHASE is required" && exit 1)
	@test -n "$(SLICE)"  || (echo "Error: SLICE is required" && exit 1)
	./scripts/run-logged.sh "$(PHASE)" "$(SLICE)" "$(SCRIPT)" $(ARGS)

probe:
	./scripts/run-logged.sh "Phase-0" "Bootstrap" "./scripts/preflight-probe.sh"
