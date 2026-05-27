# Packaging idanTranscribes for Windows

Recommended release path:

1. Push the v2 source code to GitHub and create a tag, for example `v2.0.0`.
2. Build Windows executables from that tagged commit.
3. Package the executables with Inno Setup.
4. Upload the installer as a GitHub Release asset.

## Best approach

Use PyInstaller for the `.exe` files and Inno Setup for the installer.

- Docker is not a good fit for desktop distribution.
- A native installer is simpler for end users.
- The PyQt6 GUI should be the primary shipped app.
- The launcher can remain as an optional console entry point.

## Build prerequisites

Install the build dependency:

```powershell
python -m pip install -r requirements-build.txt
```

Then install the runtime dependencies into the same environment used for packaging:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements_gui.txt
```

## Build the executables

```powershell
powershell -ExecutionPolicy Bypass -File .\build_windows.ps1
```

This produces:

- `dist/idanTranscribes/idanTranscribes.exe`
- `dist/idanTranscribesLauncher/idanTranscribesLauncher.exe`

## Build the installer

Open `packaging/idanTranscribes.iss` in Inno Setup and compile it.

The installer expects the `dist` folder produced by the build script.

The compiled installer is written to:

- `packaging/output/idanTranscribes-Setup-fixed.exe`

## Release workflow

A clean release flow is:

1. Commit and push the code.
2. Tag the commit as `v2.0.0`.
3. Build the exe and installer from that tag.
4. Publish the installer on GitHub Releases.

That gives you a reproducible source snapshot and a downloadable installer from the same version.

## GitHub Actions

The workflow in `.github/workflows/release.yml` builds the executables and installer automatically when you push a tag like `v2.0.0`.

It uploads these release assets:

- `packaging/output/idanTranscribes-Setup-fixed.exe`
- `dist/idanTranscribes/idanTranscribes.exe`
- `dist/idanTranscribesLauncher/idanTranscribesLauncher.exe`
