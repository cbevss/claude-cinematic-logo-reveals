// Build a paused GSAP timeline from the JSON written by scripts/strokegen.py.
//
//   import gsap from 'gsap';
//   import {DrawSVGPlugin} from 'gsap/DrawSVGPlugin';
//   gsap.registerPlugin(DrawSVGPlugin);
//   const timeline = buildReveal(gsap, svgElement, schedule);
//   timeline.play();
//
// The <svg> element is emptied, then filled with one <path> per contour, because DrawSVG and
// dash patterns both treat a compound path as one stroke that restarts on every subpath.

const SVG_NS = 'http://www.w3.org/2000/svg';

function addPath(svg, attributes) {
  const path = svg.ownerDocument.createElementNS(SVG_NS, 'path');
  for (const [name, value] of Object.entries(attributes)) {
    path.setAttribute(name, String(value));
  }
  svg.appendChild(path);
  return path;
}

export function buildReveal(gsap, svg, schedule) {
  svg.replaceChildren();
  svg.setAttribute('viewBox', schedule.viewBox.join(' '));
  const timeline = gsap.timeline({paused: true, defaults: {ease: 'power3.inOut'}});
  const fills = schedule.fills.map((f) =>
    addPath(svg, {d: f.d, fill: f.colour, 'fill-rule': f.rule, 'fill-opacity': 0}),
  );
  const outlines = [];
  for (const c of schedule.contours) {
    const path = addPath(svg, {
      d: c.d,
      fill: 'none',
      stroke: c.colour,
      'stroke-width': c.width,
      'stroke-linejoin': 'round',
    });
    // Hidden until its start time, so no renderer can leave a cap dot on the start point.
    gsap.set(path, {visibility: 'hidden'});
    timeline.set(path, {visibility: 'visible'}, c.start);
    timeline.fromTo(path, {drawSVG: '0%'}, {drawSVG: '100%', duration: c.end - c.start}, c.start);
    if (!c.keepStroke) {
      outlines.push(path);
    }
  }
  if (fills.length) {
    const duration = schedule.fillEnd - schedule.fillStart;
    timeline.to(fills, {attr: {'fill-opacity': 1}, duration, ease: 'none'}, schedule.fillStart);
    if (outlines.length) {
      timeline.to(outlines, {opacity: 0, duration, ease: 'none'}, schedule.fillStart);
    }
  }
  return timeline;
}
