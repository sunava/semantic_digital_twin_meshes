"""Paths shared by the room builders."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ROOM = ROOT / 'environments' / 'aicor_sofa_room'
OBJECTS = ROOM / 'objects' / 'sofa_room'
