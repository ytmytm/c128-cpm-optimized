.DEFAULT_GOAL := all
BANK23 ?= n
ACIA ?= n
ACIA_ADDR ?= de00
valid = $(and $(filter 1,$(words $(1))),$(filter $(2),$(1)))
ifeq ($(call valid,$(BANK23),y n),)
$(error BANK23 must be y or n)
endif
ifeq ($(call valid,$(ACIA),y n),)
$(error ACIA must be y or n)
endif
ifeq ($(call valid,$(ACIA_ADDR),de00 df00 d700),)
$(error ACIA_ADDR must be de00, df00 or d700)
endif
suffix := $(if $(filter y,$(ACIA)),-$(ACIA_ADDR))
standard_disk := build/standard$(suffix).d71
expanded_disk := build/expanded$(suffix).d71
.PHONY: image
image: $(if $(filter y,$(BANK23)),$(expanded_disk),$(standard_disk))
.PHONY: all standard expanded help test clean
all: standard expanded
standard: $(standard_disk)
expanded: $(expanded_disk)
help:
	@echo 'make [all]    Build both bootable D71 images'
	@echo 'make image BANK23=y|n ACIA=y|n ACIA_ADDR=de00|df00|d700 (defaults n, n, de00)'
	@echo 'make standard Build for a stock C128 with optional REU (M:)'
	@echo 'make expanded Build for a 256 KiB C128 with N: and optional REU'
	@echo 'make test     Exercise the images under VICE x128'
	@echo 'make benchmark Compare FastCPM and both profiles (KIB=1..31, default 20)'
	@echo 'make test-1581 D81=path  Exercise a disposable CP/M D81 on unit 9'
	@echo 'make test-formats D81=path  Format and benchmark both 1581 layouts on scratch disks'
	@echo 'make clean    Remove generated files'
build/RunCPM: $(wildcard tools/runcpm/*.h) tools/runcpm/main.c
	@mkdir -p build
	$(CC) -std=gnu99 -O2 tools/runcpm/main.c -lncurses -o $@
build/ctools/ctools build/ctools/cformat &: $(wildcard tools/ctools/*)
	@mkdir -p build/ctools
	cp tools/ctools/* build/ctools/
	$(MAKE) -C build/ctools -f makefile.unx ctools cformat
build/%.d71: tools/build.py assets/cpmfast.d71 $(wildcard bios/* tools/cpm/* assets/programs/*.COM) build/RunCPM build/ctools/ctools build/ctools/cformat
	python3 tools/build.py $*
test: all
	PROFILE_SUFFIX="$(suffix)" python3 tests/vice.py
clean:
	rm -rf build

.PHONY: benchmark test-1581
KIB ?= 20
benchmark: all
	PROFILE_SUFFIX="$(suffix)" python3 tests/vice.py --benchmark-kib $(KIB) assets/cpmfast.d71 standard expanded
test-1581: standard
	PROFILE_SUFFIX="$(suffix)" TEST_D81="$(D81)" python3 tests/vice.py 1581

.PHONY: test-formats
test-formats: build/standard.d71
	@test -f "$(D81)" || { echo 'Set D81 to a reference C128 CP/M D81'; exit 1; }
	python3 -B tests/formats.py "$(D81)"
