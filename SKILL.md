---
name: image-to-editable-svg
description: Convert raster images, screenshots, diagrams, slides, logos, scientific figures, and UI mockups into editable SVG files. Use when Codex needs to transform an image into an SVG where text remains editable as SVG text elements and graphics remain editable as SVG shapes or paths, especially when the user asks for "可编辑", "editable SVG", "文字可编辑", "图案可编辑", "图片转 SVG", or similar.
---

# Image to Editable SVG

## Goal

Produce an SVG that can be edited in Illustrator, Inkscape, Figma, PowerPoint importers, or a text editor. Prefer a clean redraw with editable text and grouped SVG shapes over automatic raster tracing.

## Workflow

1. Inspect the source image.
   - If given a file path, run `file`, `sips -g pixelWidth -g pixelHeight`, or another dimension check.
   - If the image is attached in the conversation, visually inspect it and use any available local path only when provided.
   - Identify layout, text, colors, icons, chart elements, arrows, labels, and repeated components.

2. Choose the conversion mode.
   - Use **editable redraw** for slides, diagrams, tables, scientific figures, UI screenshots, flowcharts, logos with text, and anything the user wants to edit.
   - Use **path tracing** only for simple non-text silhouettes or logos. Recreate any text as `<text>`, not outlines.
   - Use **raster-in-SVG embedding** only when explicitly requested or when a photographic/texture element cannot reasonably be redrawn. Label embedded raster groups clearly.

3. Create the SVG scaffold.
   - Use the original image width and height as the `viewBox`.
   - Optional helper:

```bash
python3 /Users/layne/.codex/skills/image-to-editable-svg/scripts/new_svg.py input.png output.svg --title "Editable redraw"
```

4. Redraw the figure as structured SVG.
   - Keep text as `<text>` and use `text-anchor`, `tspan`, and style classes for alignment.
   - Use editable shapes: `<rect>`, `<circle>`, `<ellipse>`, `<line>`, `<polyline>`, `<polygon>`, and `<path>`.
   - Put related elements in `<g id="...">` groups with meaningful names.
   - Define reusable colors, fonts, gradients, and classes in `<style>` or `<defs>`.
   - For Chinese text, use a fallback stack such as `"PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", Arial, sans-serif`.
   - Approximate illustrative icons with simple editable shapes when exact vector source is unavailable.

5. Validate and preview.
   - Run `xmllint --noout output.svg` when available.
   - Render a PNG preview with `sips -s format png output.svg --out /tmp/preview.png`, `qlmanage -t`, `rsvg-convert`, or another available renderer.
   - Use `view_image` on the preview and fix overlaps, clipping, wrong scale, missing text, and spacing issues.
   - Check that the final file does not contain `<image>` unless embedding was intentional:

```bash
rg -n "<image" output.svg || true
rg -o "<text" output.svg | wc -l
```

6. Deliver the file.
   - Give the absolute file link.
   - Mention whether the SVG is a full editable redraw, a partial redraw with embedded raster pieces, or a simple SVG wrapper.
   - If fidelity is approximate, say so briefly and identify the parts most likely to need human polish.

## Editing Standards

- Do not convert text to paths when editability is requested.
- Avoid `foreignObject`; it is less portable across SVG editors.
- Preserve original canvas ratio unless the user asks for a new size.
- Keep the SVG source readable enough that future edits are practical.
- Do not claim pixel-perfect conversion when the image was manually reconstructed.
