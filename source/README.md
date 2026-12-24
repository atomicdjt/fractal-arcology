# Source and planning tests

`fractal_addon/` is extracted byte-for-byte from the extension ZIP. The planning tests use the Python standard library.

From this `source/` directory, run:

```powershell
python -B -m unittest discover -s tests -v
```

The source is licensed as declared in `fractal_addon/blender_manifest.toml` and the included LICENSE. Blender-specific operators require Blender.
