#!/bin/bash
# Test-only x128. The mixed fixture selects the geometry by filename.
set -eu
f=$PWD/build/mfm
format=${1:-ibm}
case "$format" in
    ibm) geometry=1 ;;
    kaypro) geometry=2; f="$f/$format" ;;
    maxi) geometry=3; f="$f/$format" ;;
    mixed) geometry=4; f="$f/$format" ;;
    *) exit 2 ;;
esac
patchfile=$PWD/tests/vice-1571-mfm.patch
mkdir -p "$f/drive/iec"
cd "${RAMEXP:?}/1581-RAMBOard-FirstBank/vice/vice/src"
cat >"$f/m.mk" <<'EOF'
include Makefile
private:
	$(COMPILE) -DVICE_1571_MFM=$(GEOM) -DVICE_1571_MFM_TRACE -I. -c -o $(F)/$(OBJ).o $(F)/$(DIR)/$(OBJ).c
link:
	$(CCLD) $(AM_CFLAGS) $(CFLAGS) $(x128_LDFLAGS) $(LDFLAGS) -o $(F)/x128 $(x128_OBJECTS) $(F)/driveimage.o $(F)/wd1770.o $(F)/fdd.o $(x128_LDADD) $(LIBS)
EOF
# Keep the already built VICE tree intact. Override three archive members.
cp drive/driveimage.c "$f/drive/"
cp drive/iec/{fdd,wd1770}.c "$f/drive/iec/"
patch --batch -s -d "$f" -p3 <"$patchfile"
for o in driveimage wd1770 fdd; do
    dir=drive/iec
    if [ "$o" = driveimage ]; then dir=drive; fi
    make -C "$dir" -f "$f/m.mk" -o Makefile private F="$f" OBJ="$o" DIR="$dir" GEOM="$geometry"
done
make -o Makefile -f "$f/m.mk" link F="$f"
