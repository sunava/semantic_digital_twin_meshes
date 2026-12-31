"""Inspect exported furniture and fixtures without importing authoring code."""
import json
import os
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path


ROOM = Path(__file__).resolve().parents[1] / 'environments' / 'aicor_sofa_room'
OBJECTS = ROOM / 'objects' / 'sofa_room'
BLENDER = os.getenv('BLENDER') or shutil.which('blender')


def load_glb(path, *, binary=False):
    with path.open('rb') as asset:
        asset.seek(12)
        length = int.from_bytes(asset.read(4), 'little')
        if asset.read(4) != b'JSON':
            raise AssertionError(f'No JSON chunk in {path}')
        model = json.loads(asset.read(length))
        if binary:
            asset.seek(8, 1)
            return model, asset.read()
        return model


def check_embedded_maps(model, material):
    pbr = material['pbrMetallicRoughness']
    for slot in (pbr['baseColorTexture'], material['normalTexture'], pbr['metallicRoughnessTexture']):
        source = model['textures'][slot['index']]['source']
        image = model['images'][source]
        if 'bufferView' not in image or 'uri' in image:
            raise AssertionError(f"External image on {material.get('name')}: {image}")
    return model['textures'][pbr['baseColorTexture']['index']]['source']


def load_model(folder):
    loader = ROOM.parents[1] / 'scripts' / 'sofa_room' / 'load_in_blender.py'
    runpy.run_path(str(loader))['load'](folder)


def inspect_copy(folder, script):
    with tempfile.TemporaryDirectory() as temp:
        path = shutil.copytree(folder, Path(temp) / folder.name)
        tests = str(Path(script).resolve().parent)
        command = [BLENDER, '-b', '--factory-startup', '--python-exit-code', '1',
                   '--python-expr', f"import sys; sys.path.insert(0, {tests!r})",
                   '-P', str(Path(script).resolve())]
        run = subprocess.run(command, cwd=path, text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
        if run.returncode:
            raise AssertionError(run.stdout[-12000:])
