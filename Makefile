.DEFAULT_GOAL := all
.PHONY: all standard expanded help test clean
all: standard expanded
standard: build/standard.d71
expanded: build/expanded.d71
help:
	@echo 'make [all]    Build both bootable D71 images'
	@echo 'make standard Build for a stock C128 with optional REU (M:)'
	@echo 'make expanded Build for a 256 KiB C128 with N: and optional REU'
	@echo 'make test     Exercise the images under VICE x128'
	@echo 'make benchmark Compare FastCPM and both profiles (KIB=1..31, default 20)'
	@echo 'make test-1581 D81=path  Exercise a disposable CP/M D81 on unit 9'
	@echo 'make clean    Remove generated files'
build/RunCPM: $(wildcard tools/runcpm/*.h) tools/runcpm/main.c
	@mkdir -p build
	$(CC) -std=gnu99 -O2 tools/runcpm/main.c -lncurses -o $@
build/ctools/ctools build/ctools/cformat &: $(wildcard tools/ctools/*)
	@mkdir -p build/ctools
	cp tools/ctools/* build/ctools/
	$(MAKE) -C build/ctools -f makefile.unx ctools cformat
build/%.d71: tools/build.py assets/cpmfast.d71 $(wildcard bios/* tools/cpm/*) build/RunCPM build/ctools/ctools build/ctools/cformat
	python3 tools/build.py $*
test: all
	python3 tests/vice.py
clean:
	rm -rf build

.PHONY: benchmark test-1581
KIB ?= 20
benchmark: all
	python3 tests/vice.py --benchmark-kib $(KIB) assets/cpmfast.d71 standard expanded
test-1581: standard
	TEST_D81="$(D81)" python3 tests/vice.py 1581
