# Use the configured, built VICE 3.10 tree. Put all new files in OUT.
# Invoke from the VICE src and src/drive/iec directories as documented.
include Makefile

.PHONY: crc-object crc-link
crc-object:
	sed '/fdd_raw_write((uint8_t)(crc \& 0xff));/i\            if (!memcmp(buffer, "ZPM3-BAD-CRC-512", 16)) { fprintf(stderr, "Injected CRC error at %d/%d/%d\\n",drv->track,drv->head,s+1); crc ^= 1; }' fdd.c >$(OUT)/fdd.c
	grep -q 'Injected CRC error' $(OUT)/fdd.c
	$(COMPILE) -I. -c -o $(OUT)/fdd.o $(OUT)/fdd.c

crc-link:
	$(CCLD) $(AM_CFLAGS) $(CFLAGS) $(x128_LDFLAGS) $(LDFLAGS) -o $(OUT)/x128 $(x128_OBJECTS) $(OUT)/fdd.o $(x128_LDADD) $(LIBS)
