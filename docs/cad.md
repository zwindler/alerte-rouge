# CAD - Customizing & Generating STLs

## Quick start

Open `cad/gyrophare.scad` in OpenSCAD, then change `render_mode` at the bottom of the file to preview the part you want:

```openscad
render_mode = "base";      // Base only
render_mode = "cap";       // Cap only
render_mode = "assembly";  // Full assembly with translucent cap
```

### Generating STLs

```bash
# Base
openscad -D 'render_mode="base"' --render -o cad/model-base.stl cad/gyrophare.scad

# Cap
openscad -D 'render_mode="cap"' --render -o cad/model-cap.stl cad/gyrophare.scad
```

### Generating previews (PNG with colors)

```bash
# Base
openscad -D 'render_mode="base"' --imgsize 800,600 --projection p --viewall \
  -o cad/preview-base-side.png cad/gyrophare.scad

# Cap
openscad -D 'render_mode="cap"' --imgsize 800,600 --projection p --viewall \
  -o cad/preview-cap-side.png cad/gyrophare.scad

# Assembly
openscad -D 'render_mode="assembly"' --imgsize 800,600 --projection p --viewall \
  -o cad/preview-assembly-side.png cad/gyrophare.scad
```

> Note: omit `--render` to keep colors in PNGs. It uses the preview engine (needs a display).

## Customizing dimensions

All parameters are at the top of `cad/gyrophare.scad`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `esp_l` | 51.6 | ESP32 board length (mm) |
| `esp_w` | 28.8 | ESP32 board width (mm) |
| `esp_h` | 4.6 | ESP32 board + components height (mm) |
| `usb_w` | 9 | USB-C plug width (mm) |
| `usb_h` | 4.5 | USB-C plug height (mm) |
| `ring_od` | 48 | NeoPixel ring outer diameter (mm) |
| `ring_id` | 30.7 | NeoPixel ring inner diameter (mm) |
| `ring_h` | 3 | NeoPixel ring thickness (mm) |
| `btn_d` | 6 | Button diameter (mm) |
| `wall` | 2.5 | Wall thickness (mm) |
| `cl` | 0.3 | Print tolerance (clearance, mm) |
| `base_d` | 70 | Base outer diameter (mm) |
| `base_h` | 26 | Base height (mm) |
| `cap_h` | 36 | Cap height (mm) |

### Useful tweaks

- **Larger/smaller ring**: change `ring_od`, `ring_id`, `ring_h`
- **Different ESP32 board**: adjust `esp_l`, `esp_w`, `esp_h`, and USB dimensions
- **Tighter/looser fit**: decrease/increase `cl` (the lip/groove joint uses `cl` for clearance)
- **Wall thickness**: `wall` affects strength and print time
- **Cap height**: `cap_h` makes the cone taller or shorter
