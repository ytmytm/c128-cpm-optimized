import java.nio.file.Files;
import java.nio.file.Path;
import scala.runtime.AbstractFunction0;
import ucesoft.cbm.CBMComputer;
import ucesoft.cbm.CBMComputer$;
import ucesoft.cbm.c128.C128;
import ucesoft.cbm.c128.FunctionROMType$;
import ucesoft.cbm.cpu.Z80;
import ucesoft.cbm.peripheral.vdc.VDC;

class K64Boot {
    static volatile C128 machine;

    public static void main(String[] args) throws Exception {
        try {
            CBMComputer$.MODULE$.turnOn(new AbstractFunction0<CBMComputer>() {
                public CBMComputer apply() {
                    machine = new C128();
                    // Avoid the 1.9.0 command-line NORMAL loader MatchError.
                    // Install before cold initialization to preserve VDC reset order.
                    try {
                        machine.mmu().configureFunctionROM(true,
                                Files.readAllBytes(Path.of(System.getProperty("test.servant"))),
                                FunctionROMType$.MODULE$.NORMAL());
                    } catch (Exception e) {
                        throw new IllegalStateException(e);
                    }
                    return machine;
                }
            }, args);
            long deadline = System.nanoTime() + 90_000_000_000L;
            while (System.nanoTime() < deadline) {
                Thread.sleep(25);
                if (machine.mmu().RAM().read(0x5f60, 1) == 0x43 &&
                    machine.mmu().RAM().read(0x5f61, 1) == 0x50 &&
                    machine.mmu().RAM().read(0x5f62, 1) == 0x4d &&
                    machine.mmu().RAM().read(0x5f63, 1) == 0x21) {
                    System.out.println("CP/M PROFILE.SUB guest marker passed");
                    System.exit(0);
                }
            }
            machine.clock().pause();
            var z80Field = C128.class.getDeclaredField("z80");
            z80Field.setAccessible(true);
            System.out.println("Z80=" + ((Z80) z80Field.get(machine)).getRegisters());
            var vdcField = C128.class.getDeclaredField("vdc");
            vdcField.setAccessible(true);
            var vdc = (VDC) vdcField.get(machine);
            int[] screen = vdc.ucesoft$cbm$peripheral$vdc$VDC$$ram;
            for (int row = 0; row < 25; row++) {
                StringBuilder line = new StringBuilder();
                for (int col = 0; col < 80; col++) {
                    int c = screen[row * 80 + col] & 127;
                    line.append((char) (c < 32 ? c + 64 : c));
                }
                System.out.println(line);
            }
            throw new IllegalStateException("Boot timeout, CPU PC=" +
                    Integer.toHexString(machine.cpu().getPC()));
        } catch (Throwable t) {
            t.printStackTrace();
            System.exit(1);
        }
    }
}
