import app.ApplicationManager;
import config.ConfigState;
import config.EnvironmentVariables;
import input.MultiplayerControllerManager;
import java.nio.file.Files;
import java.nio.file.Path;
import model.commodore128.StartC128;
import rom.ROMHandler;

class Z64Boot {
    public static void main(String[] args) throws Exception {
        try {
            ConfigState.getInstance().initialise();
            EnvironmentVariables.allowDisplay = false;
            MultiplayerControllerManager.getInstance().getControllerManager().initSDLGamepad();
            StartC128 machine = (StartC128) ApplicationManager.getApp("c128");
            byte[] input = Files.readAllBytes(Path.of(args[0]));
            int[] rom = new int[input.length];
            for (int i = 0; i < rom.length; i++) {
                rom[i] = input[i] & 255;
            }
            ROMHandler.updateC128Rom("c128", "kernal", rom);
            // Z64K does not load a path from VICE's -intfrom option.
            byte[] functionROM = Files.readAllBytes(Path.of(args[1]));
            int[] lo = ROMHandler.getSystemROM("c128", "internallo");
            int[] hi = ROMHandler.getSystemROM("c128", "internalhi");
            if (lo.length != 16384 || hi.length != 16384) {
                throw new IllegalStateException("Unexpected function ROM size");
            }
            for (int i = 0; i < 16384; i++) {
                lo[i] = functionROM[i] & 255;
                hi[i] = functionROM[16384 + i] & 255;
            }
            machine.startUp(new String[] {
                    "-vdc", "-warp", "-c128fullbanks", "-drive8type", args[3], "-8", args[2]
            });
            // Select four physical RAM banks explicitly in this emulator API.
            machine.c128pla.setRamMask(3);
            long deadline = System.nanoTime() + 90_000_000_000L;
            while (System.nanoTime() < deadline) {
                Thread.sleep(25);
                if (machine.getTime() > 0 &&
                    machine.c128pla.getRAM(0x5f60) == 0x43 &&
                    machine.c128pla.getRAM(0x5f61) == 0x50 &&
                    machine.c128pla.getRAM(0x5f62) == 0x4d &&
                    machine.c128pla.getRAM(0x5f63) == 0x21) {
                    System.out.println("CP/M PROFILE.SUB guest marker passed");
                    System.exit(0);
                }
            }
            throw new IllegalStateException("Boot timeout: " +
                    machine.c128pla.vdc.getScreenCharacters());
        } catch (Throwable t) {
            t.printStackTrace();
            System.exit(1);
        }
    }
}
