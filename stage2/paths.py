# Release export: machine-specific locations replaced with home/environment expressions.
"""Explicit location views over immutable receipts; statement data is unchanged."""
import json, os, pathlib

def configure_external(alias=None, *, activate=True):
    """The approved alias also selects external defaults when the disk is absent.

    Inspect the link itself, not target existence: a disconnected drive must
    enable the failing guard rather than fall back to the legacy internal tree.
    """
    external = os.environ.get('STAGE1_EXTERNAL_VOLUME')
    alias = pathlib.Path.home() / 'stage1-runs' if alias is None else pathlib.Path(alias)
    if not external and alias.is_symlink():
        target = pathlib.Path(os.path.abspath(alias.parent / os.readlink(alias)))
        if target == pathlib.Path(str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__')) + '/stage1-runs'):
            external = str(__import__('os').environ.get('STAGE1_EXTERNAL_VOLUME', '/__RUN_VOLUME__'))
            if activate:
                os.environ['STAGE1_EXTERNAL_VOLUME'] = external
                os.environ.setdefault('STAGE1_EXTERNAL_UUID', 'D0DCBEDE-E931-47B9-8A61-95E5E535EC06')
                os.environ.setdefault('STAGE1_EXTERNAL_FAILURE_MARKER', external + '/proof-reducer/stage1-migration-20261206/drive-failure-marker.json')
    return external
external = configure_external(activate=False)
data_root = str(pathlib.Path(external) / 'stage2-runs') if external else str(__import__('pathlib').Path.home()) + '/stage2-runs'
G = pathlib.Path(os.environ.get('STAGE2_RUN_ROOT', data_root + '/fold-s2-1205'))
M = pathlib.Path(os.environ.get('STAGE2_MEASURE_ROOT', data_root + '/measure-1205'))

def volume_policy():
    configure_external()
    from stage1.volume_guard import active
    return active()

def relocate(value):
    mappings = []
    if os.environ.get('STAGE2_RUN_ROOT') or external:
        mappings.append((str(__import__('pathlib').Path.home()) + '/stage2-runs', str(G.parent)))
    stage1 = os.environ.get('STAGE2_STAGE1_ROOT') or (str(pathlib.Path(external) / 'stage1-runs') if external else None)
    if stage1:
        mappings.append((str(__import__('pathlib').Path.home()) + '/stage1-runs', stage1))
    for old, new in mappings:
        if value == old or value.startswith(old + '/'):
            return new + value[len(old):]
    return value

def location_view(value, field=''):
    if isinstance(value, dict):
        return {k: location_view(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [location_view(v, field) for v in value]
    path_fields = {'root', 'run', 'result', 'trial', 'source', 'ilean', 'olean', 'other_olean', 'target_olean', 'path', 'log', 'cache', 'setup', 'workspace'}
    if isinstance(value, str) and (field in path_fields or field.endswith(('_path', '_root'))):
        return relocate(value)
    return value

def load(path):
    return location_view(json.loads(pathlib.Path(relocate(str(path))).read_text()))
