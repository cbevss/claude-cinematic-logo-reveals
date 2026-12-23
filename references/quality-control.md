# Quality control

Sign off a master only when every line holds.

## Artwork

- [ ] `svgpath.py analyse --strict` passes, or each warning has a written reason.
- [ ] Final frame overlaid on the supplied logo at 50 percent opacity: no visible double edge.
- [ ] Proportions unchanged (width to height within 0.5 percent).
- [ ] No bevel growth, outline residue, half-transparent parts or leftover highlight on the hold.
- [ ] Clear space and minimum size meet the guideline, or the stated assumption.

## Colour

- [ ] PNG master: brand colours exact in flat areas.
- [ ] Delivered video: within 2 code values per channel, decoded with the file's tagged matrix and range, and tagged BT.709 limited range. Measured on the sample sting (PNG frames, BT.709): within 1 with the command below, but up to 3 without its scaler flags, because FFmpeg's fast conversion rounds. The default output, however, is tagged full-range BT.470BG (`yuvj420p`) with JPEG frames, or untagged with PNG frames; a player that assumes BT.709 then shifts the colours.
- [ ] Background matches the edit it will cut against.

```bash
ffmpeg -ss 4.8 -i sting.mp4 -vf scale=flags=accurate_rnd+full_chroma_int+full_chroma_inp:in_color_matrix=bt709:in_range=tv,format=rgb24 -frames:v 1 hold.png
```

## Timing and sound

- [ ] Logo complete on the planned hit frame, not one before or after (check by frame-stepping).
- [ ] Sound hit between 40 ms early and 60 ms late; same frame preferred.
- [ ] Hold at least 1.5 s, or `0.5 + words / 3 + 1` seconds with copy (a working rule of this skill, not a standard).
- [ ] Hold frames identical: compare the first and last hold frame as PNG (`--sequence`). Do not judge this on H.264: in the sample, pixels at edges were still 12 code values off on the first hold frame and 3 off later, while the PNG frames matched exactly.
- [ ] Audio tail ends before the picture does; no click at the cut.

## Frame and safety

- [ ] Logo and copy inside graphics safe (5 percent per side, 16:9).
- [ ] Nothing important under platform interface on vertical versions.
- [ ] No more than three flashes in any second.
- [ ] Reads at 360 pixels wide; thin strokes survive one re-encode.
- [ ] Web versions honour `prefers-reduced-motion`.

## Rights

- [ ] The client owns or licenses the logo.
- [ ] Sting and fonts licensed for this use, with a record.
- [ ] Tool licences checked (Remotion company licence where required).
