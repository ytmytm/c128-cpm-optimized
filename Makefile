.DEFAULT_GOAL := all
BANK23 ?= n
GEORAM ?= n
TPA60 ?= n
ZCCP ?= n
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
zsuffix := $(if $(filter y,$(ZCCP)),-zccp)
suffix := $(if $(filter y,$(TPA60)),-tpa60)$(if $(filter y,$(ACIA)),-$(ACIA_ADDR))$(if $(filter y,$(GEORAM)),-geo)$(zsuffix)
standard_disk := build/standard$(suffix).d71
expanded_disk := build/expanded$(suffix).d71
.PHONY: image
selected := $(if $(filter y,$(BANK23)),$(expanded_disk),$(standard_disk))
image: $(selected) $(selected:.d71=.d64) $(selected:.d71=.d81)
.PHONY: all standard expanded help test clean
all: standard expanded
standard: $(standard_disk) $(standard_disk:.d71=.d64) $(standard_disk:.d71=.d81)
expanded: $(expanded_disk) $(expanded_disk:.d71=.d64) $(expanded_disk:.d71=.d81)
help:
	@echo 'make [all]    Build bootable D64, D71 and D81 images for both profiles'
	@echo 'make image BANK23=y|n GEORAM=y|n ZCCP=y|n ACIA=y|n ACIA_ADDR=de00|df00|d700 (defaults n, n, n, n, de00)'
	@echo 'TPA60=y       Bank BIOS routines for a 60K GENCPM TPA (default n)'
	@echo 'make standard Build for a stock C128 with optional REU (M:)'
	@echo 'make expanded Build for a 256 KiB C128 with N: and optional REU'
	@echo 'make test     Exercise the images under VICE x128'
	@echo 'make benchmark Compare FastCPM and both profiles (KIB=1..31, default 20)'
	@echo 'make benchmark-bios-paths PATH_MODE=const|idle|0|1|app  Research BIOS paths (0/1/app require GEORAM=y)'
	@echo 'make trace-bios-paths Count BIOS calls and CPU handoffs during PIP through N: and M:'
	@echo 'make test-1581 D81=path  Exercise a disposable CP/M D81 on unit 9'
	@echo 'make test-formats D81=path  Format and benchmark both 1581 layouts on scratch disks'
	@echo 'make test-boot Check D64/D71/D81 startup on IEC units 8, 9 and 10'
	@echo 'make test-startup-kernal64 KERNAL64_LIB=path  Check startup in Kernal64 with the private ROM and Servant'
	@echo 'make test-startup-z64k Z64K_JAR=path  Check startup in Z64K with the private ROM and Servant'
	@echo 'make test-servant Test both private ROM halves with Servant 4.85, menu/BASIC boot on 8/10'
	@echo 'make test-georam Check automatic format and persistence across cold starts'
	@echo 'make test-interrupts Check Z80 interrupt state and RAM IRQ/NMI vectors'
	@echo 'make test-reu  Verify eight REU geometries and high-address file writes'
	@echo 'make test-multio Verify drive selection and time single and grouped REU writes'
	@echo 'make test-bank23-full Fill N: from D71, verify disk-full and physical RAM/readback (REU off)'
	@echo 'make benchmark-mw MW_DIR=path Run the standalone BMARK and IOMARK programs'
	@echo 'make benchmark-ram Compare Z80 and 8502 sector transfers'
	@echo 'make rom-vdc       Build the optional 80-column U35 (PASMO and C128_KERNAL override defaults)'
	@echo 'make rom-images   Build named 16/32 KiB EPROM images (ROMDIR overrides C64 ROM location)'
	@echo 'make rom-images-64 Build all three sizes using PRIVATE_ROM64 (private-roms/ by default)'
	@echo 'make verify-cxrom  Reassemble the archived Commodore ROM and check its digest'
	@echo 'make test-z64k-vdc Z64K_JAR=/path/to/Z64K.jar  Verify console operations and interleaved VDC pixels'
	@echo 'make test-rom-runtime  Compare experimental U35 routines in x128 (requires Pasmo)'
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
build/%.d81: build/%.d71 assets/1581-system-track.bin tools/d81.py
	python3 tools/d81.py $< assets/1581-system-track.bin $@
build/%.d71: build/1571.bin tools/build.py assets/cpmfast.d71 $(wildcard bios/* tools/cpm/* assets/programs/*.COM assets/zccp/*) build/RunCPM build/ctools/ctools build/ctools/cformat
	python3 tools/build.py $*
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
benchmark-bios-paths: $(selected)
	python3 -B tests/experiments/z80-bios/paths.py $< $(PATH_MODE)
trace-bios-paths: build/expanded.d71
	python3 -B tests/experiments/z80-bios/trace.py
test-1581: standard
	PROFILE_SUFFIX="$(suffix)" TEST_D81="$(D81)" python3 tests/vice.py 1581

.PHONY: test-formats
test-formats: build/standard.d71
	@test -f "$(D81)" || { echo 'Set D81 to a reference C128 CP/M D81'; exit 1; }
	python3 -B tests/formats.py "$(D81)"

.PHONY: test-boot test-georam benchmark-ram
test-boot: image
	@set -e; for format in d64 d71 d81; do for unit in 8 9 10; do python3 -B tests/bootmedia.py $(selected) $$unit $$format; done; done
geo_disk := $(patsubst %-geo,%,$(patsubst %-zccp,%,$(basename $(selected))))-geo$(zsuffix).d71
test-georam: $(geo_disk)
	@set -e; for kib in 512 1024 2048 4096; do python3 -B tests/georam.py $< $$kib; done
benchmark-ram: build/expanded.d71
	python3 -B tests/ramtime.py

.PHONY: test-multio
test-multio: build/standard.d71
	python3 -B tests/multio.py

.PHONY: test-bank23-full
test-bank23-full: $(expanded_disk)
	python3 -B tests/bank23_full.py $(expanded_disk)

.PHONY: test-reu
test-reu: build/standard.d71
	@set -e; for kib in 128 256 512 1024 2048 4096 8192 16384; do python3 -B tests/reu.py $$kib; done

.PHONY: test-interrupts
test-interrupts: $(selected)
	python3 -B tests/interrupts.py $<

.PHONY: benchmark-mw
benchmark-mw: build/standard.d71
	@test -f "$(MW_DIR)/BMARK.COM" || { echo 'Set MW_DIR to the directory containing BMARK.COM and IOMARK.COM'; exit 1; }
	python3 -B tests/mwbench.py "$(MW_DIR)"

.PHONY: verify-cxrom
verify-cxrom: build/RunCPM
	python3 tools/verify_cxrom.py

.PHONY: test-rom-runtime
test-rom-runtime: build/standard.d71
	python3 -B tests/rom_runtime.py

C128_KERNAL ?= /usr/local/share/vice/C128/kernal-318020-05.bin
.PHONY: rom-vdc
rom-vdc:
	python3 tools/build_vdc_rom.py "$(C128_KERNAL)" build/kernal-318020-05-vdc.bin


Z64K_JAR ?= build/Z64K.jar
.PHONY: test-z64k-vdc
test-z64k-vdc: rom-vdc build/standard.d71
	python3 -B tests/z64k/vdc.py "$(Z64K_JAR)" --output build/z64k-vdc

# EPROM layouts follow the sibling diagnostic-rom-full project.
ROMDIR ?= /usr/local/share/vice/C128
PRIVATE_ROM64 ?= private-roms/C128-kernal-mine-64k.BIN
ROM16 := build/C128D-U35-318020-05-CPM-VDC-16K.bin
ROM32 := build/C128DCR-U32-318023-02-CPM-VDC-32K.bin
ROM64 := build/C128DCR-CPM-VDC-64K.bin

.PHONY: rom-images rom-images-64
rom-images: rom-vdc
	cp build/kernal-318020-05-vdc.bin "$(ROM16)"
	python3 tools/pack_vdc_rom.py 32 "$(ROM16)" "$(ROMDIR)/basic64-901226-01.bin" "$(ROM32)" --kernal64 "$(ROMDIR)/kernal64-901227-03.bin"

rom-images-64: rom-images
	python3 tools/pack_vdc_rom.py 64 "$(ROM16)" "$(PRIVATE_ROM64)" "$(ROM64)"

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
