.DEFAULT_GOAL := family
BANK23 ?= n
GEORAM ?= n
REU_MOVE ?= n
TPA60 ?= n
ZCCP ?= n
ACIA ?= n
ACIA_ADDR ?= de00
# Recommended runtime improvements. Hardware-specific paths are guarded by
# the selected profile; the common LDI helper is omitted with TPA60=y.
OPT_CONST ?= y
OPT_AUXIST ?= y
OPT_GEORAM ?= y
OPT_BANK23 ?= y
OPT_MOVE_LDI ?= y
OPT_ADM31 ?= y
OPT_PRINTER ?= y
OPT_ZPM3 ?= y
optimization_flags := OPT_CONST OPT_AUXIST OPT_GEORAM OPT_BANK23 OPT_MOVE_LDI OPT_ADM31 OPT_PRINTER OPT_ZPM3
export $(optimization_flags)
TEST_ROM ?=
ifneq ($(strip $(TEST_ROM)),)
VICE_X128 ?= x128
export TEST_ROM VICE_X128
export X128 := $(abspath tools/vice_with_rom.py)
endif
valid = $(and $(filter 1,$(words $(1))),$(filter $(2),$(1)))
$(foreach flag,$(optimization_flags),$(if $(call valid,$($(flag)),y n),,$(error $(flag) must be y or n)))
ifeq ($(call valid,$(BANK23),y n),)
$(error BANK23 must be y or n)
endif
ifeq ($(call valid,$(ACIA),y n),)
$(error ACIA must be y or n)
endif
ifeq ($(call valid,$(ACIA_ADDR),de00 df00 d700),)
$(error ACIA_ADDR must be de00, df00 or d700)
endif
ifeq ($(call valid,$(GEORAM),y n),)
$(error GEORAM must be y or n)
endif
ifeq ($(GEORAM)$(ACIA),yy)
ifneq ($(ACIA_ADDR),d700)
$(error GeoRAM and SwiftLink overlap unless ACIA_ADDR=d700)
endif
endif
ifeq ($(call valid,$(ZCCP),y n),)
$(error ZCCP must be y or n)
endif
ifeq ($(call valid,$(TPA60),y n),)
$(error TPA60 must be y or n)
endif
ifeq ($(call valid,$(REU_MOVE),y n),)
$(error REU_MOVE must be y or n)
endif
ifeq ($(REU_MOVE),y)
ifeq ($(GEORAM),y)
$(error REU_MOVE requires REU support and cannot be combined with GEORAM=y)
endif
ifeq ($(ACIA)$(ACIA_ADDR),ydf00)
$(error REU_MOVE requires REU support and cannot be combined with ACIA at df00)
endif
endif
zsuffix := $(if $(filter y,$(ZCCP)),-zccp)
suffix := $(if $(filter y,$(TPA60)),-tpa60)$(if $(filter y,$(REU_MOVE)),-reumove)$(if $(filter y,$(ACIA)),-$(ACIA_ADDR))$(if $(filter y,$(GEORAM)),-geo)$(zsuffix)
standard_disk := build/standard$(suffix).d71
expanded_disk := build/expanded$(suffix).d71
.PHONY: image
selected := $(if $(filter y,$(BANK23)),$(expanded_disk),$(standard_disk))
image: $(selected) $(selected:.d71=.d64) $(selected:.d71=.d81)
.PHONY: all standard expanded help test clean
all: standard expanded
standard: $(standard_disk) $(standard_disk:.d71=.d64) $(standard_disk:.d71=.d81)
expanded: $(expanded_disk) $(expanded_disk:.d71=.d64) $(expanded_disk:.d71=.d81)
family_profiles := $(foreach profile,standard expanded,$(addprefix $(profile),-de00 -d700 -geo -d700-geo -df00) $(profile))
family_disks := $(addprefix build/,$(addsuffix .d71,$(family_profiles) $(addsuffix -zccp,$(family_profiles))))
.PHONY: family test-family
family: $(family_disks) $(family_disks:.d71=.d64) $(family_disks:.d71=.d81)
	python3 -B tools/family.py $(family_disks)
test-family: family
	@set -e; for disk in $(family_disks); do \
		for media in d64 d71 d81; do python3 -B tests/bootmedia.py $$disk 8 $$media; done; \
	done
help:
	@echo 'make [family] Build 72 disks in build/release: 128k/256k, REU/GeoRAM/no M:, CCP/ZCCP'
	@echo 'make all      Build both hardware profiles with the selected configuration flags'
	@echo 'make test-family  Boot all 72 family disks and verify the installed ZCCP environment'
	@echo 'make test-release  Paired ROM release suite, RELEASE_JOBS=4 RELEASE_GROUP=all'
	@echo 'OPT_CONST/OPT_AUXIST/OPT_GEORAM/OPT_BANK23=y|n (all default y)'
	@echo 'OPT_MOVE_LDI/OPT_ADM31/OPT_PRINTER/OPT_ZPM3=y|n (all default y; common LDI omitted for TPA60)'
	@echo 'make image BANK23=y|n GEORAM=y|n ZCCP=y|n ACIA=y|n ACIA_ADDR=de00|df00|d700 (defaults n, n, n, n, de00)'
	@echo 'REU_MOVE=y    Experimental interbank DMA; reserves 64 KiB on fresh REU volumes >=512 KiB (default n)'
	@echo 'make trace-bios-paths REU_MOVE=y TRACE_WORKLOAD=file  Count actual REU-assisted moves during a 20 KiB PIP round trip'
	@echo 'TPA60=y       Bank BIOS routines for a 60K GENCPM TPA (default n)'
	@echo 'make standard Build for a stock C128 with optional REU (M:)'
	@echo 'make expanded Build for a 256 KiB C128 with N: and optional REU'
	@echo 'TEST_ROM=path  Run VICE checks/benchmarks with the selected original or optimized U35 ROM'
	@echo 'make test-optimizations  Full selectable-path acceptance matrix with original and optimized ROMs'
	@echo 'make test     Exercise the images under VICE x128'
	@echo 'make benchmark-optimizations OPT_STATE=on|off  Paired-ROM runtime-path measurements; run configurations serially'
	@echo 'make benchmark Compare FastCPM and both profiles (KIB=1..31, default 20)'
	@echo 'make benchmark-bios-paths PATH_MODE=const|idle|acia|0|1|app|multiapp|n0|n1|napp|nmultiapp  Research paths (GeoRAM: GEORAM=y; N: BANK23=y)'
	@echo 'make benchmark-boot-placement BANK23=y|n  Compare startup file placement on scratch D71s'
	@echo 'make benchmark-1541-write BANK23=y|n  Time and verify a scratch D64 PIP copy'
	@echo 'make test-keyfig BANK23=y|n  Check CONF and KEYFIG current/system-file keyboard tables'
	@echo 'make research-qterm-burst Compare original/fixed QTERM unpaced echo on a FastCPM reference disk'
	@echo 'make research-combined Test the selected runtime prototypes together and restore sources/images'
	@echo 'make research-series EXPERIMENTS="baseline const ldi gcr directory printer"  Test independent prototypes with raw logs'
	@echo 'TRACE_WORKLOAD=file|seq|seq-a|ramcopy  Use BANK23=y for the historical N:/M: trace'
	@echo 'make test-1581 D81=path  Exercise a disposable CP/M D81 on unit 9'
	@echo 'make test-formats D81=path  Format and benchmark both 1581 layouts on scratch disks'
	@echo 'make test-boot Check D64/D71/D81 startup on IEC units 8 through 11'
	@echo 'make test-startup-kernal64 KERNAL64_LIB=path  Check startup in Kernal64 with the private ROM and Servant'
	@echo 'make test-startup-z64k Z64K_JAR=path  Check startup in Z64K with the private ROM and Servant'
	@echo 'make test-servant Test both private ROM halves with Servant 4.85, menu/BASIC boot on 8/10'
	@echo 'make test-georam Check automatic format and persistence across cold starts'
	@echo 'make benchmark-apps APP_WORKLOADS="basic pascal wordstar type"  Compare stock/ZPM/ours on 1581s'
	@echo 'ROM_PROJECT=../c128-z80-rom-optimized; ROM_PAIR=y (default) pairs every application/system with the optimized ROM'
	@echo 'make test-app-basic D81=path BANK23=y|n TPA60=y|n  Run archived BASIC-80 with synthetic file I/O'
	@echo 'ZCCP=y       CP/M Plus command processor with ZCPR 3.3 compatibility; D81 also includes DIFF'
	@echo 'make test-diff ZCCP=y BANK23=y|n  Verify equal/different files with DIFF on D81'
	@echo 'make test-ramcache RAMCACHE=n128|reu512|reu1m|geo512|geo1m  Verify D81 preload scripts and search paths'
	@echo 'make test-toolkit BANK23=y|n ZCCP=y|n  Verify D81 text/archive/uu utilities with synthetic files'
	@echo 'make test-media-contents ACIA=y ACIA_ADDR=d700  Verify QTERM/all D71 files on D81 and report space'
	@echo 'make test-qterm-irq ACIA=y ACIA_ADDR=de00|df00|d700  Verify QTERM receive banking'
	@echo 'make test-interrupts Check Z80 interrupt state and RAM IRQ/NMI vectors'
	@echo 'make test-reu  Verify eight REU geometries and high-address file writes'
	@echo 'make test-multio GEORAM=y|n BANK23=y|n Verify MOVE and grouped RAM-disk writes'
	@echo 'make test-bank23-full Fill N: from D71, verify disk-full and physical RAM/readback (REU off)'
	@echo 'make benchmark-mw MW_DIR=path Run the standalone BMARK and IOMARK programs'
	@echo 'make benchmark-ram Compare Z80 and 8502 sector transfers'
	@echo 'make demo-gif Record VDC boot/apps/REU/ACIA slideshow (requires Python Pillow)'
	@echo 'make clean    Remove generated files'
build/RunCPM: $(wildcard tools/runcpm/*.h) tools/runcpm/main.c
	@mkdir -p build
	$(CC) -std=gnu99 -O2 tools/runcpm/main.c -lncurses -o $@
build/ctools/ctools build/ctools/cformat &: $(wildcard tools/ctools/*)
	@mkdir -p build/ctools
	cp tools/ctools/* build/ctools/
	$(MAKE) -C build/ctools -f makefile.unx ctools cformat
build/1571.bin: tools/boot/1571.asm
	@mkdir -p build
	acme -o $@ $<
build/%.d64: build/%.d71 tools/d64.py tools/d81.py
	python3 -B tools/d64.py $< $@
build/%.d81: build/%.d71 assets/1581-system-track.bin tools/d81.py tools/ramcache.py $(wildcard assets/d81/*)
	python3 -B tools/d81.py $< assets/1581-system-track.bin $@
.PHONY: optimization-force
build/optimization-flags.json: optimization-force tools/optimizations.py
	python3 -B tools/optimizations.py $@
build/%.d71: build/1571.bin build/optimization-flags.json tools/build.py tools/optimizations.py $(wildcard zpm3/*.ASM zpm3/*.py) $(wildcard tests/experiments/z80-bios/*.patch) $(if $(filter y,$(REU_MOVE)),tests/experiments/z80-bios/reu-move.patch) assets/cpmfast.d71 $(wildcard bios/* tools/cpm/* assets/programs/*.COM assets/zccp/*) build/RunCPM build/ctools/ctools build/ctools/cformat
	python3 -B tools/build.py $*
test: all
	PROFILE_SUFFIX="$(suffix)" python3 tests/vice.py
clean:
	rm -rf build

.PHONY: benchmark test-1581
KIB ?= 20
benchmark: all
	PROFILE_SUFFIX="$(suffix)" python3 tests/vice.py --benchmark-kib $(KIB) assets/cpmfast.d71 standard expanded

.PHONY: benchmark-bios-paths trace-bios-paths
PATH_MODE ?= const
TRACE_WORKLOAD ?= file
benchmark-bios-paths: $(selected)
	python3 -B tests/experiments/z80-bios/paths.py $< $(PATH_MODE)
trace-bios-paths: $(selected)
	python3 -B tests/experiments/z80-bios/trace.py $< $(TRACE_WORKLOAD)
test-1581: standard
	PROFILE_SUFFIX="$(suffix)" TEST_D81="$(D81)" python3 tests/vice.py 1581

.PHONY: test-formats
test-formats: build/standard.d71
	@test -f "$(D81)" || { echo 'Set D81 to a reference C128 CP/M D81'; exit 1; }
	python3 -B tests/formats.py "$(D81)"

.PHONY: test-boot test-georam benchmark-ram
test-boot: image
	@set -e; for format in d64 d71 d81; do for unit in 8 9 10 11; do python3 -B tests/bootmedia.py $(selected) $$unit $$format; done; done
geo_disk := $(patsubst %-geo,%,$(patsubst %-zccp,%,$(basename $(selected))))-geo$(zsuffix).d71
test-georam: $(geo_disk)
	@set -e; for kib in 512 1024 2048 4096; do python3 -B tests/georam.py $< $$kib; done
benchmark-ram: build/expanded.d71
	python3 -B tests/ramtime.py

.PHONY: test-multio
test-multio: $(selected)
	python3 -B tests/multio.py $< $(if $(filter y,$(GEORAM)),--georam)

.PHONY: test-bank23-full
test-bank23-full: $(expanded_disk)
	python3 -B tests/bank23_full.py $(expanded_disk)

.PHONY: test-reu
test-reu: $(standard_disk)
	python3 -B tests/reu_boundary.py $<
	@set -e; for kib in 128 256 512 1024 2048 4096 8192 16384; do PROFILE_SUFFIX="$(suffix)" python3 -B tests/reu.py $$kib; done
	PROFILE_SUFFIX="$(suffix)" python3 -B tests/reu.py 512 --legacy
	PROFILE_SUFFIX="$(suffix)" python3 -B tests/reu.py 512 --reserved

.PHONY: test-interrupts
test-interrupts: $(selected)
	python3 -B tests/interrupts.py $<

.PHONY: benchmark-mw
benchmark-mw: build/standard.d71
	@test -f "$(MW_DIR)/BMARK.COM" || { echo 'Set MW_DIR to the directory containing BMARK.COM and IOMARK.COM'; exit 1; }
	python3 -B tests/mwbench.py "$(MW_DIR)"

# ROM optimization/build/release lives in the c128-z80-rom-optimized companion.
PRIVATE_ROM64 ?= private-roms/C128-kernal-mine-64k.BIN
Z64K_JAR ?= build/Z64K.jar

SERVANT_ROM ?= build/servant.bin
.PHONY: test-servant
test-servant: all $(SERVANT_ROM)
	python3 -B tests/servant.py "$(PRIVATE_ROM64)" "$(SERVANT_ROM)"
	python3 -B tests/servant.py "$(PRIVATE_ROM64)" "$(SERVANT_ROM)" --bank 1

build/servant.bin:
	@mkdir -p build
	curl -fL https://raw.githubusercontent.com/ytmytm/c128-theservant-sd2iec/b2dabdba8923b5b92277089dd20a71ed806589ca/servant.bin -o $@
	@echo '3b503af367d81f28494c68432e7eb40a533998e2b8c326f04bbecac0847495ac  $@' | sha256sum -c -

KERNAL64_LIB ?= build/kernal64/kernal64/lib
.PHONY: test-startup-kernal64 test-startup-z64k
test-startup-kernal64: all $(SERVANT_ROM)
	python3 -B tests/alt_startup.py kernal64 "$(KERNAL64_LIB)" --rom "$(PRIVATE_ROM64)" --servant "$(SERVANT_ROM)"

test-startup-z64k: all $(SERVANT_ROM)
	python3 -B tests/alt_startup.py z64k "$(Z64K_JAR)" --rom "$(PRIVATE_ROM64)" --servant "$(SERVANT_ROM)"

.PHONY: research-series
research-series:
	python3 -B tests/experiments/z80-bios/series.py $(EXPERIMENTS)

.PHONY: benchmark-boot-placement benchmark-1541-write
benchmark-boot-placement: $(selected)
	python3 -B tests/experiments/z80-bios/boot-placement.py $<
benchmark-1541-write: $(selected:.d71=.d64)
	python3 -B tests/experiments/z80-bios/slow.py $<

.PHONY: test-keyfig
test-keyfig: $(selected)
	python3 -B tests/experiments/z80-bios/keyfig.py $<

.PHONY: test-qterm-irq
test-qterm-irq: $(selected)
	python3 -B tests/qterm_irq.py $<

.PHONY: research-combined
research-combined:
	python3 -B tests/experiments/z80-bios/combined.py

.PHONY: research-qterm-burst
research-qterm-burst: build/standard-de00.d71
	python3 -B tests/experiments/z80-bios/qterm-burst.py

.PHONY: test-media-contents
test-media-contents: all
	python3 -B tests/media_contents.py $(standard_disk)
	python3 -B tests/media_contents.py $(expanded_disk)

.PHONY: test-app-basic
test-app-basic: $(selected)
	@test -f "$(D81)" || { echo 'Set D81 to the original XmikeX zpm3.16mREU.d81 or its ZIP archive'; exit 1; }
	python3 -B tests/app_basic.py $< "$(D81)"

.PHONY: benchmark-apps
APP_WORKLOADS ?= basic pascal wordstar type
ROM_PROJECT ?= ../c128-z80-rom-optimized
ROM_PAIR ?= $(if $(TYPE_ROM_PAIR),$(TYPE_ROM_PAIR),y)
STOCK_ROM ?= $(ROM_PROJECT)/assets/roms/kernal.318020-05.bin
benchmark-apps: build/standard.d81
	python3 -B tests/app_performance.py --workloads $(APP_WORKLOADS) --rom-project "$(ROM_PROJECT)" --stock-rom "$(STOCK_ROM)" $(if $(filter y,$(ROM_PAIR)),--optimized-rom)

.PHONY: test-toolkit
test-toolkit: $(selected) $(selected:.d71=.d81)
	python3 -B tests/toolkit.py $(selected)

.PHONY: test-diff
test-diff: $(selected) $(selected:.d71=.d81)
	@test "$(ZCCP)" = y || { echo 'DIFF requires ZCCP=y'; exit 1; }
	python3 -B tests/diff.py $(selected)

.PHONY: test-ramcache
RAMCACHE ?= reu512
test-ramcache: $(selected) $(selected:.d71=.d81)
	python3 -B tests/ramcache.py $(selected) $(RAMCACHE)

.PHONY: test-optimizations
test-optimizations:
	python3 -B tests/optimization_suite.py

.PHONY: benchmark-optimizations
OPT_STATE ?= on
benchmark-optimizations:
	python3 -B tests/optimization_performance.py $(OPT_STATE)

.PHONY: test-build-branches
test-build-branches: build/RunCPM
	python3 -B tests/build_branch_guard.py

.PHONY: demo-gif
DEMO_IMAGE ?= build/standard-d700.d81
demo-gif: $(DEMO_IMAGE)
	python3 -B tools/demo_gif.py $(DEMO_IMAGE)

.PHONY: test-release
RELEASE_JOBS ?= 4
RELEASE_GROUP ?= all
test-release: family
	python3 -B tests/release.py --jobs $(RELEASE_JOBS) --group $(RELEASE_GROUP) --rom-project "$(ROM_PROJECT)" $(family_disks)

.PHONY: disassemble-zpm3 benchmark-directory
disassemble-zpm3:
	python3 -B tools/disassemble_zpm3.py

DIRECTORY ?= normal
benchmark-directory: $(expanded_disk)
	PROFILE_SUFFIX="$(suffix)" python3 -B tests/vice.py --directory $(DIRECTORY) --benchmark-kib $(KIB) expanded
