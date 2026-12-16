/* Chromium's WebGL flags for check.mjs and figures.mjs: SwiftShader, so the 3D chart draws the same on any
   machine, unless CHROMIUM_ARGS replaces them (e.g. CHROMIUM_ARGS="--ignore-gpu-blocklist" for a real GPU). */

const SWIFTSHADER = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
export const GL_ARGS = process.env.CHROMIUM_ARGS ? process.env.CHROMIUM_ARGS.split(/\s+/).filter(Boolean) : SWIFTSHADER;
