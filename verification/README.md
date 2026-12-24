# Verification

`blender-verification.json` records a fresh isolated ZIP install, native operations, GLB export and import, 12 preset/seed cases, and the 56-item catalog check. `blend-audit.json` records the inspected example and kit datablocks.

The script `verify_blender.py` expects the extension ZIP and an isolated profile directory. Run the following from the package root in a new PowerShell window, adjusting the Blender executable path if needed:

```powershell
$verificationProfile = Join-Path (Get-Location).Path "verification-run"
New-Item -ItemType Directory -Path $verificationProfile -Force | Out-Null
$env:BLENDER_USER_RESOURCES = $verificationProfile
$extensionZip = (Resolve-Path "extension/fractal_arcology-0.1.0.zip").Path
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup --disable-autoexec --threads 4 --python-exit-code 1 --python "verification/verify_blender.py" -- $extensionZip $verificationProfile
```

The script refuses to install if the extension repository resolves outside the specified profile directory. It writes its test output inside that directory. This check runs on the current machine and Blender build.
