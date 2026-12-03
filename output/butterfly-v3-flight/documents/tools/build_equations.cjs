"use strict";

// Install sharp and mathjax-full@3.2.2 in a Node project reachable from this file.
const fs = require("fs");
const path = require("path");
const sharp = require("sharp");
const mj = (name) => require("mathjax-full/" + name);
const { mathjax } = mj("js/mathjax.js");
const { TeX } = mj("js/input/tex.js");
const { SVG } = mj("js/output/svg.js");
const { liteAdaptor } = mj("js/adaptors/liteAdaptor.js");
const { RegisterHTMLHandler } = mj("js/handlers/html.js");
const { AllPackages } = mj("js/input/tex/AllPackages.js");

const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const doc = mathjax.document("", {
  InputJax: new TeX({ packages: AllPackages }),
  OutputJax: new SVG({ fontCache: "local" }),
});
const ASSETS = path.resolve(__dirname, "../assets");
const DPI = 600;
const PAD_EM = 0.20;
const TARGET_PT = 13;

// Angular amplitude A must be defined in radians in the accompanying prose.
// In the energy relation E is Wh, power W, and estimated t is seconds.
const equations = [
  {
    name: "wing-loading",
    latex: String.raw`\frac{W}{S}=\frac{mg}{S}`,
  },
  {
    name: "flapping",
    latex: String.raw`\begin{aligned}
      \theta(t)&=A\sin(2\pi f t),\\[4pt]
      \left|\dot{\theta}\right|_{\max}&=2\pi f A,\qquad
      \left|\ddot{\theta}\right|_{\max}=(2\pi f)^2 A
      \end{aligned}`,
  },
  {
    name: "torque",
    latex: String.raw`\begin{aligned}
      \tau_{\mathrm{req}}&\approx J_{\mathrm{w}}\ddot{\theta}
      +\tau_{\mathrm{aero}}+\tau_{\mathrm{friction}}
      +\tau_{\mathrm{elastic}}+\tau_{\mathrm{coupling}},\\[4pt]
      J_{\mathrm{w}}&=\int r^2\,\mathrm{d}m
      \end{aligned}`,
  },
  {
    name: "similarity",
    latex: String.raw`\begin{aligned}
      U_{\mathrm{flap}}&=4A f r_2,\\[4pt]
      \mathrm{Re}&=\frac{\rho U_{\mathrm{flap}}\bar{c}}{\mu},\qquad
      k_{\infty}=\frac{\pi f\bar{c}}{U_{\infty}}
      \end{aligned}`,
  },
  {
    name: "energy",
    latex: String.raw`\begin{aligned}
      P(t)&=V(t)I(t),\\[4pt]
      t&\approx\frac{3600\left(E_{\mathrm{available}}-E_{\mathrm{reserve}}\right)}{P_{\mathrm{avg}}}
      \end{aligned}`,
  },
];

function renderSvg(latex) {
  const outer = adaptor.outerHTML(doc.convert(latex, { display: true }));
  if (outer.includes("data-mjx-error") || outer.includes("mjx-merror")) {
    throw new Error("MathJax reported a TeX error: " + latex);
  }
  let svg = outer.slice(outer.indexOf("<svg"), outer.lastIndexOf("</svg>") + 6);
  if (!svg.startsWith("<svg")) throw new Error("No SVG output");
  const vbMatch = svg.match(/viewBox="([^"]+)"/);
  if (!vbMatch) throw new Error("No viewBox");
  const [vx, vy, vw, vh] = vbMatch[1].split(/\s+/).map(Number);
  // MathJax SVG glyphs use 1000 coordinate units per em. Convert em to an
  // intentional print size, rather than enlarging every formula to page width.
  const wEm = vw / 1000 + 2 * PAD_EM;
  const hEm = vh / 1000 + 2 * PAD_EM;
  const fontPt = Math.min(TARGET_PT, 6.8 * 72 / wEm);
  if (fontPt < 12) throw new Error("Formula needs another line to retain >=12pt print type");
  const widthIn = wEm * fontPt / 72;
  const heightIn = hEm * fontPt / 72;
  const p = PAD_EM * 1000;
  svg = svg.replace(/viewBox="[^"]+"/, `viewBox="${vx-p} ${vy-p} ${vw+2*p} ${vh+2*p}"`)
    .replace(/\bwidth="[^"]+"/, `width="${widthIn * DPI}px"`)
    .replace(/\bheight="[^"]+"/, `height="${heightIn * DPI}px"`)
    .replace(/currentColor/g, "#000000");
  if (!svg.includes('xmlns="http://www.w3.org/2000/svg"')) {
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ');
  }
  return { svg, fontPt, widthIn, heightIn };
}

(async function main() {
  fs.mkdirSync(ASSETS, { recursive: true });
  const widths = {};
  for (const equation of equations) {
    const rendered = renderSvg(equation.latex);
    const target = path.join(ASSETS, `equation-${equation.name}.png`);
    // Explicit SVG pixel dimensions avoid librsvg's double DPI scaling for
    // physical in/pt SVG sizes. Render these vector paths at the target pixels.
    const result = await sharp(Buffer.from(rendered.svg), { density: 72 })
      .flatten({ background: "#ffffff" }).png().withMetadata({ density: DPI }).toFile(target);
    const entry = {
      file: path.basename(target),
      insert_width_in: Number(rendered.widthIn.toFixed(4)),
      insert_height_in: Number(rendered.heightIn.toFixed(4)),
      math_font_pt: Number(rendered.fontPt.toFixed(3)),
      width_px: result.width,
      height_px: result.height,
      dpi: DPI,
      background: "white",
    };
    widths[equation.name] = entry;
    console.log(JSON.stringify(entry));
  }
  fs.writeFileSync(path.join(ASSETS, "equation-widths.json"), JSON.stringify(widths, null, 2) + "\n");
})().catch((error) => { console.error(error); process.exit(1); });
