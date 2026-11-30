// Z64K v3 Java 11 source-file launcher. The guest holds bank 1 with DI
// at each checkpoint so the host can collect a coherent CPU readback.
import app.ApplicationManager;
import config.ConfigState;
import config.EnvironmentVariables;
import input.MultiplayerControllerManager;
import model.commodore128.StartC128;
import rom.ROMHandler;
import java.nio.file.Files;
import java.nio.file.Path;

class VdcProbe {
    public static void main(String[] args) throws Exception {
        try {
            run(args);
        } catch (Throwable t) {
            t.printStackTrace();
            System.exit(1);
        }
        System.exit(0);
    }

    static void run(String[] args) throws Exception {
        ConfigState.getInstance().initialise();
        EnvironmentVariables.allowDisplay = false;
        MultiplayerControllerManager.getInstance().getControllerManager().initSDLGamepad();
        StartC128 machine = (StartC128) ApplicationManager.getApp("c128");
        byte[] image = Files.readAllBytes(Path.of(args[0]));
        if (image.length != 16384) throw new IllegalArgumentException("Expected 16 KiB U35");
        int[] rom = new int[image.length];
        for (int i = 0; i < rom.length; i++) rom[i] = image[i] & 255;
        machine.startUp(new String[]{"-vdc", "-vdc" + args[2] + "kb", "-warp", "-drive8type", "1581", "-8", args[1]});
        for (int stage = 0; stage <= 16; stage++) {
            long deadline = System.nanoTime() + 120_000_000_000L;
            do {
                Thread.sleep(10);
                if (System.nanoTime() > deadline)
                    throw new IllegalStateException("Timeout at checkpoint " + stage + "\n" +
                            machine.c128pla.vdc.getScreenCharacters());
            } while (machine.getTime() == 0 || machine.c128pla.getRAM(0x6200) != 0x51 ||
                     machine.c128pla.getRAM(0x6201) != 0x47 ||
                     machine.c128pla.getRAM(0x6204) != stage);
            if (stage == 0) {
                // Boot with one firmware for every run, then install the
                // candidate while the guest waits in TPA RAM with IRQs masked.
                ROMHandler.updateC128Rom("c128", "kernal", rom);
                int[] window = ROMHandler.getSystemROM("c128", "cpmrom");
                for (int i = 0; i < 4096; i++)
                    if (window[i] != rom[4096+i]) throw new IllegalStateException("Unexpected live Z80 ROM");
            } else if (stage <= 11 || stage >= 15) {
                byte[] data = new byte[4096];
                for (int i = 0; i < data.length; i++) data[i] = (byte)machine.c128pla.getRAM(0x7000+i);
                Files.write(Path.of("cells" + stage), data);
                byte[] ticks = new byte[64];
                for (int i = 0; i < ticks.length; i++) ticks[i] = (byte)machine.c128pla.getRAM(0x6100+i);
                Files.write(Path.of("ticks" + stage), ticks);
            } else {
                // Wait a whole emulated second for the base registers to
                // latch and a complete VDC frame to reach the renderer.
                int time = machine.getTime();
                while (machine.getTime() < time + 2) {
                    Thread.sleep(10);
                    if (System.nanoTime() > deadline) throw new IllegalStateException("VDC frame timeout");
                }
                var vdc = machine.c128pla.vdc;
                vdc.vdu.videoSignal.debugSS(true);
                Files.write(Path.of("screen" + stage + ".png"),
                        vdc.vdu.requestScreenshot(240, 696, 40, 232, vdc.palettes[0]));
                vdc.vdu.videoSignal.debugSS(false);
            }
            machine.c128pla.updateRAM(0x6205, stage);
        }
    }
}
