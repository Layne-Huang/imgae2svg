---
name: image-to-editable-svg
description: Convert raster images, screenshots, diagrams, slides, logos, scientific figures, and UI mockups into editable SVG files. Use when Codex needs to transform an image into an SVG where text remains editable as SVG text elements and graphics remain editable as SVG shapes or paths, especially when the user asks for "可编辑", "editable SVG", "文字可编辑", "图案可编辑", "图片转 SVG", or similar.
---

# Image to Editable SVG

## Goal

Produce an SVG that can be edited in Illustrator, Inkscape, Figma, PowerPoint importers, or a text editor.  
Use a **hybrid approach by default**: structural elements (panels, arrows, text, charts, tables) are fully editable SVG primitives; complex photorealistic or illustrated icons (biological cells, molecular models, protein structures, 3-D renders) are cropped from the source image and embedded as base64 `<image>` elements inside named `<g>` groups so they remain moveable and replaceable.

---

## Step 1 — Inspect and Inventory

Run dimension check on the source file:

```bash
sips -g pixelWidth -g pixelHeight input.png
# or: python3 -c "from PIL import Image; im=Image.open('input.png'); print(im.size)"
```

Do a systematic inventory — write it out before touching any code:

| Region ID | Type | Bounding box (x, y, w, h) | Conversion mode |
|-----------|------|--------------------------|-----------------|
| header    | text panel | ... | full SVG redraw |
| icon-cell-1 | biological illustration | ... | **embed** |
| arrow-main | flow arrow | ... | full SVG redraw |
| chart-scatter | data chart | ... | full SVG redraw |
| ... | | | |

**Conversion mode decision rules:**

| Region type | Mode |
|-------------|------|
| Text, labels, headings | Always full SVG `<text>` |
| Rectangular panels, boxes, borders | Full SVG `<rect>`/`<path>` |
| Data charts (scatter, bar, line) | Full SVG shapes |
| Flowchart arrows, connectors | Full SVG `<path>` with markers |
| Simple geometric icons (network nodes, bar-charts, pill shapes) | Full SVG |
| Biological cell illustrations with color gradients | **Embed** (base64) |
| Photorealistic molecular/protein 3-D renders | **Embed** (base64) |
| DNA/RNA 3-D ribbon diagrams | **Embed** (base64) |
| Complex textures, photographs | **Embed** (base64) |
| Logo mark that is a simple flat shape | Full SVG path trace |

---

## Step 2 — Crop and Encode Icon Regions

For every region marked **embed**, crop it from the source image and encode it. Use the helper:

```bash
python3 /Users/layne/.codex/skills/image-to-editable-svg/scripts/crop_icons.py \
  --input input.png \
  --regions "icon-cell-1:x,y,w,h" "icon-mol-1:x,y,w,h" \
  --out-dir /tmp/icons/
```

If the system `python3` cannot import Pillow (`PIL`), call `load_workspace_dependencies` and run the helper with the bundled Python path it returns.

Or inline Python:

```python
from PIL import Image
import base64, io

def crop_b64(path, x, y, w, h, fmt="PNG"):
    im = Image.open(path).crop((x, y, x+w, y+h))
    buf = io.BytesIO()
    im.save(buf, format=fmt)
    return base64.b64encode(buf.getvalue()).decode()

# Example:
b64 = crop_b64("input.png", 120, 95, 80, 80)
# Use in SVG as: <image href="data:image/png;base64,{b64}" x="..." y="..." width="..." height="..."/>
```

Scale coordinates from displayed image size to original pixel size if needed (`original_px = displayed_px × scale_factor`).

---

## Step 3 — Build the SVG Scaffold

Use original pixel dimensions as the `viewBox`. Set `preserveAspectRatio="xMidYMid meet"`:

```bash
python3 /Users/layne/.codex/skills/image-to-editable-svg/scripts/new_svg.py \
  input.png output.svg --title "Hybrid editable redraw"
```

Define all reusable resources in `<defs>`:

```xml
<defs>
  <!-- Color palette as named gradients -->
  <linearGradient id="grad-navy" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#243a7a"/>
    <stop offset="100%" stop-color="#1a2d60"/>
  </linearGradient>

  <!-- Arrow markers per color theme -->
  <marker id="arr-purple" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
    <polygon points="0 0,10 3.5,0 7" fill="#7b52ab"/>
  </marker>

  <!-- Shared style classes -->
  <style>
    text { font-family: 'PingFang SC','Noto Sans CJK SC','Microsoft YaHei',Arial,sans-serif; }
    .panel-label  { font-size: 16px; font-weight: bold; fill: white; }
    .section-head { font-size: 14px; font-weight: bold; }
    .body-text    { font-size: 11px; fill: #333; }
    .caption      { font-size: 9px;  fill: #666; }
  </style>
</defs>
```

---

## Step 4 — Redraw Structural Elements

### Panels and backgrounds
Use `<rect>` with `rx` for rounded corners. Apply gradient fills or flat colors matching the source:

```xml
<rect x="348" y="62" width="1096" height="328" rx="10" fill="url(#grad-purple)" opacity="0.12"/>
<rect x="348" y="62" width="1096" height="40"  rx="10" fill="#7b52ab"/>
```

### Text — always `<text>`, never outlines
- Use `text-anchor="middle"` for centered labels, `"start"` for left-aligned
- Chinese fallback stack: `'PingFang SC','Noto Sans CJK SC','Microsoft YaHei',Arial,sans-serif`
- Use `<tspan dy="1.2em">` for multi-line text within a box

### Flow arrows — thick, curved, styled
Match the visual weight of arrows in the original. Use cubic Bézier paths with `stroke-linecap="round"`:

```xml
<!-- Large curved arrow between sections -->
<path d="M 334,250 C 345,250 345,220 356,215"
      fill="none" stroke="#7b52ab" stroke-width="5"
      stroke-linecap="round" marker-end="url(#arr-purple)"/>

<!-- Straight thick arrow -->
<line x1="780" y1="245" x2="812" y2="245"
      stroke="#7b52ab" stroke-width="3" marker-end="url(#arr-purple)"/>
```

Use `stroke-width` ≥ 3 for main flow arrows. The original typically uses 4–6 px visual weight.

### Data charts (scatter, bar, line) — full SVG
Reproduce axes, gridlines, data points, and trend lines using `<line>`, `<circle>`, `<rect>`, `<path>`.

### Embedded icon regions
Place each cropped icon in a named group at the correct position:

```xml
<g id="icon-scrna-seq" transform="translate(32, 105)">
  <!-- base64 PNG of the original cell illustration -->
  <image href="data:image/png;base64,{BASE64_DATA}"
         x="0" y="0" width="80" height="80"
         preserveAspectRatio="xMidYMid meet"/>
  <!-- Editable label below — ALWAYS as SVG text, never baked into the image -->
  <text x="40" y="92" text-anchor="middle" class="body-text cn-bold">scRNA-seq</text>
  <text x="40" y="104" text-anchor="middle" class="caption">单细胞转录组</text>
</g>
```

**Critical rule:** Even when the icon itself is embedded, labels and captions MUST be separate `<text>` elements outside the `<image>` tag.

---

## Step 5 — Quality Checks

```bash
# 1. XML well-formedness
xmllint --noout output.svg && echo "valid ✓"

# 2. Confirm all labels are text (not image data)
rg -o "<text" output.svg | wc -l   # should be ≥ expected label count

# 3. Embedded image count matches inventory
rg -o "<image" output.svg | wc -l

# 4. Render preview
python3 -c "
import cairosvg
cairosvg.svg2png(url='output.svg', write_to='/tmp/preview.png', output_width=1456)
print('rendered ✓')
"
```

Visually inspect the preview against the original. Fix:
- Text clipping outside boxes (adjust font size or line breaks)
- Arrow tips not aligning to panel edges
- Icon scale mismatch (adjust `width`/`height` on `<image>`)
- Missing text elements (grep source image text against SVG `<text>` content)

---

## Step 6 — Deliver

Link the output file. State clearly:
- Which elements are **fully editable** (panels, arrows, text, charts)
- Which elements are **embedded raster icons** (listed by group ID) — these can be replaced by vector artwork later
- Fidelity notes: any text approximated from visual inspection that may need correction

If the user will open the result in **Adobe Illustrator**, also deliver an Illustrator-safe artifact:
- Avoid SVG `<marker>` arrowheads; Illustrator and PowerPoint-style importers may render marker arrowheads as giant triangles. Draw arrowheads as ordinary `<polygon>` or `<path>` elements instead.
- Do not rely only on `href="data:image/png;base64,..."` for embedded raster crops. Browsers render data URI images, but Illustrator often drops them. Either create a PDF for Illustrator import, or export a package with external PNG assets and an SVG that references them with `href` and `xlink:href`.
- For the highest reliability in Illustrator, create a companion PDF from the SVG after rendering verifies correctly; Illustrator usually preserves vector text/shapes and embedded raster images when opening the PDF.

---

## Editing Standards

- Text is always `<text>` — never outline-converted, never inside `<image>` data.
- Avoid `foreignObject`; it breaks most SVG editors.
- Keep `<g id="...">` groups with descriptive IDs for every logical element.
- Do not embed the entire source image — only specific icon crops.
- Prefer `stroke-linecap="round" stroke-linejoin="round"` on decorative paths.
- Preserve the original canvas aspect ratio unless resizing is requested.
- Label all `<image>` groups with a comment describing the icon content:
  `<!-- icon: scRNA-seq cell cluster illustration -->`
- Claim "hybrid editable redraw" not "full vector redraw" when icons are embedded.
- When Illustrator compatibility is requested or implied, use ordinary polygon/path arrowheads instead of SVG markers, and provide a PDF or external-asset SVG package for raster crops.
