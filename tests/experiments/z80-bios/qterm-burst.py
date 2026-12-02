"""Compare unpaced QTERM echo on the same FastCPM system; an exploratory probe."""
from pathlib import Path
import subprocess,sys,shutil
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root/'tests'))
import bootmedia
original_run=subprocess.run
ctools=root/'build/ctools/ctools'
base=root/'build/research-series/qterm-burst';base.mkdir(parents=True,exist_ok=True)
for variant in ('original','fixed'):
 work=base/variant;work.mkdir(exist_ok=True)
 (work/'serial.bin').unlink(missing_ok=True)
 (work/'monitor').unlink(missing_ok=True)
 (work/'qterm.com').unlink(missing_ok=True)
 disk=work/'reference.d71';shutil.copyfile(root/'assets/cpmfast.d71',disk)
 original_run([ctools,disk,'e','help.hlp'],check=True,capture_output=True)
 for name in ('INITACIA.COM','QTERM.COM'):shutil.copyfile(root/'assets/programs'/name,work/name)
 if variant=='fixed':
  (work/'QTERM.COM').unlink()
  original_run([ctools,root/'build/standard-de00.d71','g','qterm.com'],cwd=work,check=True,capture_output=True)
  (work/'qterm.com').rename(work/'QTERM.COM')
 (work/'ECHO.CHT').write_bytes(b'-QTERM6551-QTERM6551-30-1-2-0-\r\n!Q\r\n\x1a')
 original_run([ctools,disk,'p',work/'INITACIA.COM',work/'QTERM.COM',work/'ECHO.CHT'],check=True,capture_output=True)
 def bounded(args,**kw):
  if str(args[0])=='x128':kw['timeout']=30
  return original_run(args,**kw)
 bootmedia.subprocess.run=bounded
 try:
  bootmedia.boot(work,disk,8,'d71',['initacia','qterm echo.cht'],['-acia1','-acia1mode','1','-acia1base','0xde00','-myaciadev','0','-rsdev1','|tee -a serial.bin'])
  print(variant,'PASS',flush=True)
 except (subprocess.TimeoutExpired,subprocess.CalledProcessError,RuntimeError) as e:
  print(variant,type(e).__name__,(work/'serial.bin').read_bytes() if (work/'serial.bin').exists() else b'',flush=True)
 finally:bootmedia.subprocess.run=original_run
