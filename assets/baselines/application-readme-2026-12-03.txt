C128 CP/M - SYSTEM AND APPLICATION DISK
=====================================

This disk combines the project's C128 CP/M BIOS with additional applications.
The BIOS supports 1541/1571/1581 media and optional memory/serial hardware.
Hardware options are selected when building the disk, not by this document.

GETTING STARTED
---------------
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
C                   Compile; R compiles and runs the program.
O                   Select compilation options, including COM output.
Q                   Return to CP/M from the main menu.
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
The default serial setting is 9600 baud, 8 data bits, no parity, 1 stop bit.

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
