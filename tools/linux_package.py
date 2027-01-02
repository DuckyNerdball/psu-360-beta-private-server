"""The server for Linux as dist/psu-server-linux-<version>.tar.gz: the program, its script (Linux line ends, allowed to run), settings and readme. usage: linux_package.py <version>. Added 2026-12-31."""
import io, os, sys, tarfile, time
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); src = os.path.join(root, 'linuxserver'); version = sys.argv[1]
exe = os.path.join(src, 'bin', 'Release', 'net48', 'PSUServerLinux.exe')
if version.encode('utf-16-le') not in open(exe, 'rb').read(): sys.exit('STOPPED: PSUServerLinux.exe is not version ' + version)
out = os.path.join(root, 'dist', 'psu-server-linux-' + version + '.tar.gz'); os.makedirs(os.path.dirname(out), exist_ok=True)
with tarfile.open(out, 'w:gz') as tar:
    for name, path, mode in (('psu-server.sh', src, 0o755), ('psu-server.conf', src, 0o644), ('README.txt', src, 0o644), ('psu', src, 0o755), ('psu-server.service', src, 0o644), ('PSUServerLinux.exe', os.path.dirname(exe), 0o644), ('PSUServerLinux.exe.config', os.path.dirname(exe), 0o644)):
        data = open(os.path.join(path, name), 'rb').read()
        if not name.startswith('PSUServerLinux'): data = data.replace(b'\r\n', b'\n')
        info = tarfile.TarInfo('psu-server/' + name); info.size, info.mode, info.mtime = len(data), mode, int(time.time()); tar.addfile(info, io.BytesIO(data))
print('linux package:', out, os.path.getsize(out), 'bytes')
