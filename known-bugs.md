[< Back](https://github.com/FractalScripts/magnyfie-magnifier)

# Known Bugs

Machine: Windows 11 Pro, AMD Ryzen 7

Multi-Monitor issues:

1. When Attach to Mouse is enabled and zoom is off, moving the cursor to a different monitor will re-enable zoom

2. When Bordered mode is off, moving the zoom window to another monitor will make the monitor go completely black and start growing
   
   - This reverts when you move it back, but the increased size stays
   
   - Does not apply when Borderless is on

Packing issues:

1. When using pyinstaller, an error relating numpy will appear
   
   - This is mitigated by adding `--hidden-import numpy._core._exceptions --hidden-import numpy._core._multiarray_umath` before the script path
   
   - (This is the command used for v1.0.0: `pyinstaller --noconfirm --onedir --windowed --icon "[PATH]\Magnyfie\ico\icon1.ico" --clean  --hidden-import numpy._core._exceptions --hidden-import numpy._core._multiarray_umath  "[PATH]\Magnyfie\Magnyfie.py"`)
