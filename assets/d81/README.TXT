C128 CP/M - SYSTEM AND APPLICATION DISK
=====================================

This disk combines the project's C128 CP/M BIOS with additional applications.
The BIOS supports 1541/1571/1581 media and optional memory/serial hardware.
Hardware options are selected when building the disk, not by this document.

GETTING STARTED
---------------
The boot unit becomes A: by swapping its assignment with IEC unit 8.
Boot from #8:  A:=#8,  B:=#9, C:=#10, D:=#11.
Boot from #10: A:=#10, B:=#9, C:=#8,  D:=#11.
Absent units are not skipped: without #9, B: still refers to #9.

DIR                 List files on the current disk.
SHOW                Report disk and system information.
HELP                Read the CP/M help database.
TYPE README.TXT     Display this guide again.
PIP B:=A:FILE.TXT    Copy a file from A: to B:.
PIP B:=A:*.*[R]      Include system-marked files in a wildcard copy.

EDITING TEXT
------------
WS                  Start WordStar 3.00 and select a document.
WS NOTES.TXT        Open a document directly.
Ctrl-K D            Save the document and return to the WordStar menu.
Ctrl-K X            Save the document and leave WordStar.
Ctrl-K Q            Abandon editing (confirmation may be required).
WordStar loads WSMSGS.OVR and WSOVLY1.OVR from its application disk.
MAILMRGE.OVR is its mail-merge overlay.
ED                  CP/M's small line-oriented text editor.
WordStar is configured for the C128's ADM-31 terminal emulation.

TURBO PASCAL 3.00A
------------------
TURBO               Start the Pascal editor/compiler (ADM-31 terminal).
W                   Select the work file from the main menu.
E                   Edit the selected source file.
Ctrl-K D            Leave the editor and return to the main menu.
S                   Save the work file to disk (from the main menu).
E                   Resume editing after saving.
C                   Compile; R compiles and runs the program.
O                   Select compilation options, including COM output.
Q                   Return to CP/M from the main menu.
To save and quit: Ctrl-K D, then S, then Q.
For Ctrl-K D: hold CTRL and press K, release CTRL, then press D.
Ctrl-K D alone keeps edits in memory; it does not save to disk.
TINST               Configure the compiler/editor terminal installation.
TLIST               List Pascal source with formatting.
Keep TURBO.MSG, TURBO.OVR and TURBOMSG.OVR beside TURBO.COM.
TINST uses TINST.DTA, TINST.MSG and TINSTMSG.OVR.
Create your own .PAS work file; personal archived sources are not included.

MICROSOFT BASIC-80 5.21
----------------------
MBASIC              Start the BASIC interpreter.
MBASIC DEMO.BAS     Load and run a BASIC program.
NEW                 Clear the current BASIC program.
10 PRINT "HELLO"     Enter a numbered program line.
RUN                 Execute the program.
LIST                Display the program.
SAVE "DEMO"         Save a BASIC program.
LOAD "DEMO"         Load a saved BASIC program.
SYSTEM              Return from BASIC to CP/M.
MBASIC comes from XmikeX's ZPM3 BootDisk V6.2b archive.

DISK AND SYSTEM TOOLS
---------------------
PIP                 Copy files; [R] includes system files, [O] copies binary.
TYPE                Display an ASCII text file.
ERASE               Remove files.
RENAME              Change a file name.
SET                 Change CP/M file attributes and disk settings.
SETDEF              Select CP/M command-search and console defaults.
SUBMIT              Execute a .SUB command file.
DEVICE              Configure console, printer and auxiliary devices.
DATE                Display or set the CP/M date/time.
DISKINFO            Show the selected drive's geometry.
FORMAT              Commodore disk formatter, including the 1581 layout.
FORMAT81            Alternative Gene Pizzetta 1581 formatter.
Formatting destroys files. Select the intended work disk carefully.
CONF / KEYFIG       Configure BIOS and keyboard settings, when present.
C1571               Select the 1571 drive mode.

ADDITIONAL TOOLS FROM XMIKEX
---------------------------
VDE file.txt        Compact VDE 2.66 text editor, installed for C128.
Ctrl-K S            Save the file and continue editing in VDE.
Ctrl-K X            Save the file and exit VDE to CP/M.
Ctrl-K Q            Quit VDE without saving the current changes.
Ctrl-K D            Save the file and load another file in VDE.
These VDE commands use WordStar-style keys: CTRL+K, then S/X/Q/D.
SUPERZAP            Menu-based file and disk-sector editor, version 3.3.
GREP pattern file   Search text using the bundled CP/M pattern matcher.
GREP ALPHA IN.TXT >MATCH.TXT   Save matches (includes a file header).
SORT <IN.TXT >OUT.TXT         Sort ASCII lines alphabetically.
WC file.txt         Count lines, words and characters.
CRCK file.txt       Calculate the legacy CP/M checksum.
CRCK file.txt F     Also write checksums to CRCKLIST.CRC.
CRCK.DOC           Describes the checksum utility.
DIFF is included only in images built with ZCCP=y (ZCPR 3.3 compatible).
DIFF LEFT.TXT RIGHT.TXT /IV   Compare bytes, show offsets, ignore dates.
DIFF LEFT.TXT RIGHT.TXT /IQ uses quiet output; run DIFF without arguments for its options.

PMARC SAVE FILE.TXT              Create/update SAVE.PMA.
PMEXT SAVE                      List members of SAVE.PMA.
PMEXT SAVE A:                   Extract all members to A:.
PMEXT SAVE FILE.TXT=RESTORE.TXT   Extract a member under a new name.
UNARC SAVE.ARC                  List an ARC archive.
UNARC SAVE.ARC A:               Extract its files to A:.
UNZIP SAVE.ZIP                  List a ZIP archive.
UNZIP SAVE.ZIP A:               Extract its files to A:.
UNARJ SAVE.ARJ                  List an ARJ archive.
UNARJ E SAVE.ARJ                Extract an ARJ archive.
UNZOO l SAVE.ZOO                List a ZOO archive; x extracts, t tests.
These are legacy archive utilities; supported methods vary by version.

UUENCODE FILE.BIN    Encode a binary file as FILE.UUE for text transfer.
UUDECODE FILE.UUE    Decode a file; its header supplies the output name.
RDCBM               Rob Tillotson's Commodore DOS/GEOS to CP/M transfer.
RDCBM destinations are A: through E: and M:; choose drives in its menu.
TRANS128            MS-DOS/CP/M transfer utility for the C128 and 1571.
TRANS128's formatting command targets A:; use a separate work disk.

The full original XmikeX disk provides additional software and manuals.
Our BIOS, boot loader, QTERM, INITACIA and formatters remain the project
versions. This disk does not require the original package's 16 MiB REU.

OPTIONAL HARDWARE
-----------------
M:                  REU or GeoRAM disk, if included and detected.
N:                  Internal banks 2/3 disk on expanded builds.
GeoRAM contents survive boot when the persistent signature is recognized.
Internal-bank N: is initialized at boot; keep important files on disk.
QTERM               Serial terminal on ACIA-enabled images.
INITACIA            Enable the selected SwiftLink-compatible interface.
INITACIA OFF        Drop DTR on that interface.
QTERM and INITACIA match the ACIA address selected for this disk build.
Original CMD SwiftLink defaults to DE00; DF00 is an alternative setting.
For D700, the interface hardware must actually decode D700.
Build matching images on Linux (all three media formats are produced):
make image ACIA=y ACIA_ADDR=de00  -> build/standard-de00.d81
make image ACIA=y ACIA_ADDR=df00  -> build/standard-df00.d81
make image ACIA=y ACIA_ADDR=d700  -> build/standard-d700.d81
Add BANK23=y for expanded hardware, ZCCP=y for Z-System.
The build sets software addresses; it does not relocate the hardware.
Plain standard/expanded images have ACIA disabled.
The default serial setting is 9600 baud, 8 data bits, no parity, 1 stop bit.
In this C128 QTERM version, press CTRL+O, release CTRL, then:
?                   Show command help.
B                   Set baud/format; for example, enter 9600 8N1.
Q                   Return to CP/M.
,                   Hang up by briefly dropping DTR.
For CP/M programs using AUX, run these commands at the CP/M prompt:
DEVICE AUXIN:=6551
DEVICE AUXOUT:=6551
QTERM uses its own driver and does not require this AUX routing.
Use DE00 or D700 with REU; use D700 with GeoRAM. DF00 disables REU M:.
The interface must use the SwiftLink double-speed crystal.

PRELOADING PROGRAMS INTO RAM
---------------------------
Run these manually from USER 0 after booting this D81 as A:.
SUBMIT RAM512       Essentials for a 512 KiB REU (also fits GeoRAM 512).
SUBMIT RAMBIG       Full utility cache for REU/GeoRAM of 1 MiB or more.
SUBMIT RAMN128      Lean cache for N: in internal banks 2/3 (BANK23=y).
From another working drive: A:SUBMIT A:RAM512 (or RAMBIG/RAMN128).
The source is logical A:, including when booting from IEC unit 9 or 10.
The selected RAM drive must already be installed and have enough space.
ACIA at DF00 disables M:; RAMN128 requires the expanded BIOS and hardware.
A larger GeoRAM with a preserved old 512 KiB volume still needs RAM512.

RAMN128 contains Pascal with messages/overlays, MBASIC, VDE and core tools.
RAM512 also includes WordStar with its two editor overlays, text/archive
utilities and the selected serial tools. RAMBIG adds installer files,
manuals, MailMerge and the remaining system/disk utilities.
Optional programs such as QTERM and DIFF are copied only when installed.

Each script first copies PIP from A:, then runs M:PIP (or N:PIP) for
the remaining files. SETDEF/SETPTH10 also run from their copied RAM files.
Explicit RAM prefixes work before the final search-path setup.
Each script updates its explicit list of tool files in RAM user area 0.
PIP [ORW] copies system/binary files and replaces read-only cached copies.
No format or wildcard erase is performed; other RAM files are retained.
The cache is refreshed even on a recognized battery-backed GeoRAM volume.
Capacity budgets assume sufficient free blocks; leave room for work files.

The final SETDEF makes M: (or N:) first, then the current drive, then A:.
ZCCP builds also set the matching Z-System path using SETPTH10.
The working drive and temporary-file drive are left unchanged.
Run A:SETDEF to display the CP/M program search order.
Choose one cache profile; if both M: and N: are populated, a manual
SETDEF N:,M:,*,A: can put both ahead of the working drive and A:.
ZCCP also needs SETPTH10 /C N0 M0 $$ A0 for that combined path.

SETDEF affects command lookup, not the application's data-file opens.
For RAM-based overlays, log M: (or N: for Pascal) before running the
application, and use explicit disk filenames such as WS A:LETTER.TXT.
In Turbo's W menu select A:SOURCE.PAS when the source stays on disk.
Files saved to N: or an unbacked REU are lost when power is removed.

COMPARING CONSOLE SPEED
----------------------
TYPE README.TXT [NOPAGE] is a repeatable text/scrolling workload.
Compare the same file, TYPE executable, drive and 80-column display mode.
Keep the original ROM for stock/ZPM/optimized-CP/M comparisons.
An optional second run may change only the ROM to the optimized companion.
Report cold and repeated runs separately; loading and cache state matter.
Emulator warp wall time is not a measurement of C128 execution speed.
The project's benchmark records emulated cycles and PAL-time equivalents.

PROJECT INFORMATION
-------------------
Build options, provenance and benchmark results are in the GitHub project:
https://github.com/ytmytm/c128-cpm
The optional optimized Z80 ROM is a separate project:
https://github.com/ytmytm/c128-z80-rom-optimized
Keep backup copies of work disks before experimenting with system tools.
