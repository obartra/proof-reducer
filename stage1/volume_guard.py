"""Fail-closed external work volume policy; never create a missing mount point."""
import os, pathlib, plistlib, shutil, subprocess, time


class VolumeUnavailable(RuntimeError):
    pass


class VolumeGuard:
    def __init__(self, mount, uuid, *, external_floor=60_000_000_000,
                 internal_floor=15_000_000_000, reserve=11_000_000_000):
        self.mount=pathlib.Path(mount);self.uuid=uuid
        self.external_floor=external_floor;self.internal_floor=internal_floor;self.reserve=reserve
        self.device=None;self.last_info=0;self.minimum_internal_free=None
        self.check_identity(force=True)

    def check_identity(self, *, force=False):
        try:
            st=self.mount.stat()
            if self.mount.is_symlink() or st.st_dev==self.mount.parent.stat().st_dev:
                raise VolumeUnavailable('external mount is absent or replaced by an internal directory')
            if self.device is not None and st.st_dev!=self.device:
                raise VolumeUnavailable('external mount device changed during this job')
            if force or time.monotonic()-self.last_info>15:
                result=subprocess.run(['/usr/sbin/diskutil','info','-plist',str(self.mount)],capture_output=True,timeout=10)
                if result.returncode:raise VolumeUnavailable('external volume identity query failed')
                info=plistlib.loads(result.stdout)
                if info.get('VolumeUUID')!=self.uuid or info.get('MountPoint')!=str(self.mount):
                    raise VolumeUnavailable('external volume UUID/mount point mismatch')
                if not info.get('GlobalPermissionsEnabled'):
                    raise VolumeUnavailable('external ownership is disabled')
                self.last_info=time.monotonic()
            self.device=st.st_dev
            marker=os.environ.get('STAGE1_EXTERNAL_FAILURE_MARKER')
            if marker and pathlib.Path(marker).exists():
                raise VolumeUnavailable('external drive failure marker is set; no automatic retry')
        except (OSError,ValueError,subprocess.TimeoutExpired) as e:
            raise VolumeUnavailable('external volume unavailable: '+str(e)) from e

    def check(self, path=None, *, need=0, reserve=None):
        self.check_identity()
        if path is not None:
            parent=pathlib.Path(path)
            while not parent.exists() and parent!=parent.parent:parent=parent.parent
            if parent.stat().st_dev!=self.device:
                raise VolumeUnavailable('controlled write/cwd is outside the external volume: '+str(path))
        reserve=self.reserve if reserve is None else reserve
        external=shutil.disk_usage(self.mount).free;internal=shutil.disk_usage(pathlib.Path.home()).free
        self.minimum_internal_free=internal if self.minimum_internal_free is None else min(internal,self.minimum_internal_free)
        if external<=self.external_floor+reserve+need:
            raise VolumeUnavailable('external free-space admission refused: '+str(external)+' <= '+str(self.external_floor+reserve+need))
        if internal<=self.internal_floor+reserve:
            raise VolumeUnavailable('internal free-space stop: '+str(internal)+' <= '+str(self.internal_floor+reserve))
        return external


_active=None
def active():
    global _active
    mount=os.environ.get('STAGE1_EXTERNAL_VOLUME')
    if not mount:return None
    if _active is None:
        uuid=os.environ.get('STAGE1_EXTERNAL_UUID')
        if not uuid:raise VolumeUnavailable('external UUID is required')
        _active=VolumeGuard(mount,uuid)
    return _active
