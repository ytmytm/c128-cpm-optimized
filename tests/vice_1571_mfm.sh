#!/bin/bash
# Test-only x128. D81 containers use one fixed geometry per binary.
set -eu
f=$PWD/build/mfm
format=${1:-ibm}
case "$format" in
    ibm) sectors=8; size=2 ;;
    kaypro) sectors=10; size=2; f="$f/$format" ;;
    maxi) sectors=5; size=3; f="$f/$format" ;;
    *) exit 2 ;;
esac
mkdir -p "$f"
cd "${RAMEXP:?}/1581-RAMBOard-FirstBank/vice/vice/src"
cat >"$f/m.mk" <<'EOF'
include Makefile
private:
	$(COMPILE) -I. -c -o $(F)/$(OBJ).o $(F)/$(OBJ).c
link:
	$(CCLD) $(AM_CFLAGS) $(CFLAGS) $(x128_LDFLAGS) $(LDFLAGS) -o $(F)/x128 $(x128_OBJECTS) $(F)/driveimage.o $(F)/wd1770.o $(F)/fdd.o $(x128_LDADD) $(LIBS)
EOF
# Keep the already built VICE tree intact. Override three archive members.
sed '/if (unit->type != DRIVE_TYPE_1581$/a\                \&\& unit->type != DRIVE_TYPE_1571' drive/driveimage.c >"$f/driveimage.c"
sed '
    /drv->image = image;/a\    if (image->type == DISK_IMAGE_TYPE_D81) drv->motor = 1;
    /case DISK_IMAGE_TYPE_D81:/,/drv->image_sectors = 40;/ {
        s/drv->sectors = 10;/drv->sectors = '"$sectors"';/
        s/drv->sector_size = 2;/drv->sector_size = '"$size"';/
        s/drv->head_invert = 1;/drv->head_invert = 0;/
        s/drv->tracks = MAX_TRACKS_1581;/drv->tracks = 40;/
    }
    /== drv->raw.track_head) {/i\    if (drv->image && drv->image->type == DISK_IMAGE_TYPE_D81) drv->track = drv->drive->current_half_track / 2 - 1;
' drive/iec/fdd.c >"$f/fdd.c"
# Use the same ID in the raw address mark, its CRC and writeback decoder.
case "$format" in
    kaypro)
        sed -i 's/w == s + 1/w == s + (drv->raw.track_head \& 1) * 10/
            s/(s + 1)/(s + drv->head * 10)/g' "$f/fdd.c" ;;
    maxi)
        sed -i 's/w == s + 1/w == s/
            s/(s + 1)/(s)/g' "$f/fdd.c" ;;
esac
sed '/^void wd1770d_store(/,+1 { /^{$/a\    if (drv->type == DRIVE_TYPE_1571 && !(addr & 3) && drv->mynumber == 1) {\n        wd1770_set_side(drv->wd1770, drv->drives[0]->side);\n        fprintf(stderr, "CMD %02x T%d S%d HALF%d H%u\\n", byte, drv->wd1770->track, drv->wd1770->sector, drv->drives[0]->current_half_track, drv->drives[0]->side);\n    }
}' drive/iec/wd1770.c >"$f/wd1770.c"
for o in driveimage wd1770 fdd; do
    dir=drive/iec
    if [ "$o" = driveimage ]; then dir=drive; fi
    make -C "$dir" -f "$f/m.mk" -o Makefile private F="$f" OBJ="$o"
done
make -o Makefile -f "$f/m.mk" link F="$f"
