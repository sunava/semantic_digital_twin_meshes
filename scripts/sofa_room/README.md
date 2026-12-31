# Build the AICOR sofa room

For Blender inspection or simulation, use the [portable room](../../environments/aicor_sofa_room/README.md)
directly. The commands below regenerate its assets in place using Blender
3.6.23. Run them from the repository root with the complete room bundle.
Keep the existing chair, furniture URDFs and documentation.

## Furniture

Use one thread for repeatable GLB exports. Run only the generators for the
models you changed. Both sofas share the leather and panel generators.

```sh
blender -b -t 1 --factory-startup --python-exit-code 1 -P scripts/sofa_room/build.py -- large_sofa small_sofa
for model in wooden_stool floor_lamp shelving_divider tv_console; do
    blender -b -t 1 --factory-startup --python-exit-code 1 -P "scripts/sofa_room/$model.py" || exit 1
done
```

The [shared Blender loader](load_in_blender.py) imports the complete room or
a single furniture folder. To open the room, open the script in Blender's Text
Editor and run it in an empty scene. To inspect just the chair, use the Blender
Python Console with the absolute path to the repository.

```python
from pathlib import Path
import runpy
root = Path("/absolute/path/to/repository")
load = runpy.run_path(str(root / "scripts/sofa_room/load_in_blender.py"))["load"]
load(root / "environments/aicor_sofa_room/objects/sofa_room/chair")
```

Run the standalone renderer with the names of the models whose previews
need updating.

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/sofa_room/render.py -- large_sofa small_sofa wooden_stool floor_lamp shelving_divider tv_console
```

## Room and previews

Assembly generates the shell, windows and displays, sets the initial poses,
incorporates the two storage URDFs and refreshes the repository licence.

```sh
blender -b -t 1 --factory-startup --python-exit-code 1 -P scripts/sofa_room/build_room.py
blender -b --factory-startup --python-exit-code 1 -P scripts/sofa_room/preview.py
```

The preview command renders a temporary copy through the shared loader.
It checks each detail against the expected part and prints the distance
along the camera axis. Update the room README if those distances change.
Append `-- --draft` to write 320 × 240 trials to `.sofa-room-review/public/`.
Both modes reuse images when the assets, settings and PNG hashes match.

## Checks

Set `BLENDER` to the executable path to include the standalone loader,
pose, collision, clearance and preview checks.

```sh
python3 scripts/validate_resources.py
BLENDER=blender python3 -m unittest discover -s tests
```
