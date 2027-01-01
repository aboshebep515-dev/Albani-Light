#!/usr/bin/env python3
"""Apply the isolated Chrome 45/WebView 45 compatibility build patch."""
from pathlib import Path
import json
import sys

root = Path(sys.argv[1]).resolve()
pkg_path = root / "package.json"
pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
deps = pkg.setdefault("dependencies", {})
dev = pkg.setdefault("devDependencies", {})
deps.pop("@tailwindcss/vite", None)
deps["tailwindcss"] = "3.4.17"
dev.pop("tailwindcss", None)
dev["@vitejs/plugin-legacy"] = "6.1.1"
dev["acorn"] = "8.15.0"
dev["postcss-css-variables"] = "0.19.0"
pkg["dependencies"] = dict(sorted(deps.items()))
pkg["devDependencies"] = dict(sorted(dev.items()))
pkg_path.write_text(json.dumps(pkg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

(root / "vite.config.ts").write_text("""import react from '@vitejs/plugin-react';
import legacy from '@vitejs/plugin-legacy';
import { viteSingleFile } from 'vite-plugin-singlefile';
import path from 'path';
import { defineConfig } from 'vite';

export default defineConfig(() => ({
  base: './',
  build: {
    target: 'es2015',
    cssTarget: 'chrome45',
    assetsInlineLimit: 100000000,
    chunkSizeWarningLimit: 50000,
    rollupOptions: {
      output: {
        format: 'iife' as const,
        inlineDynamicImports: true,
        name: 'AlbaniHeritageApp',
      },
    },
  },
  plugins: [
    react(),
    legacy({
      targets: ['Chrome >= 45'],
      polyfills: true,
      renderLegacyChunks: true,
      renderModernChunks: false,
    }),
    viteSingleFile({ useRecommendedBuildConfig: true, removeViteModuleLoader: true }),
  ],
  resolve: {
    alias: { '@': path.resolve(__dirname, '.') },
  },
  server: {
    hmr: process.env.DISABLE_HMR !== 'true',
    watch: process.env.DISABLE_HMR === 'true' ? null : {},
  },
}));
""", encoding="utf-8")

css_path = root / "src/index.css"
css = css_path.read_text(encoding="utf-8")
old = '@import "tailwindcss";'
if css.count(old) != 1:
    raise SystemExit("Expected exactly one Tailwind v4 import in src/index.css")
css_path.write_text(css.replace(old, "@tailwind base;\n@tailwind components;\n@tailwind utilities;", 1), encoding="utf-8")

(root / "tailwind.config.cjs").write_text("""module.exports = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: { extend: {} },
  plugins: [],
};
""", encoding="utf-8")
(root / "postcss.config.cjs").write_text("""module.exports = {
  plugins: {
    tailwindcss: {},
    'postcss-css-variables': {
      preserve: false,
      preserveInjectedVariables: false,
      variables: {
        '--tw-translate-x': '0',
        '--tw-translate-y': '0',
        '--tw-rotate': '0',
        '--tw-skew-x': '0',
        '--tw-skew-y': '0',
        '--tw-scale-x': '1',
        '--tw-scale-y': '1',
        '--tw-space-y-reverse': '0',
        '--tw-gradient-from': 'transparent',
        '--tw-gradient-to': 'transparent',
        '--tw-gradient-stops': 'transparent, transparent',
        '--tw-shadow-color': 'currentColor',
      },
    },
    autoprefixer: { overrideBrowserslist: ['Chrome 45'] },
  },
};
""", encoding="utf-8")

build_script = root / "scripts/build_zips.py"
build_source = build_script.read_text(encoding="utf-8")
copy_index = '    if os.path.exists(public_index_path):\n        shutil.copy(public_index_path, os.path.join(android_pub, "index.html"))\n'
copy_with_js = copy_index + '''        # Keep the Vite legacy polyfill and app chunks beside index.html for WebView 45.
        public_dir = os.path.dirname(public_index_path)
        for filename in os.listdir(public_dir):
            source_file = os.path.join(public_dir, filename)
            if filename.endswith(".js") and os.path.isfile(source_file):
                shutil.copy(source_file, os.path.join(android_pub, filename))
                print(f"Synced Android legacy JavaScript asset: {filename}")
'''
if build_source.count(copy_index) != 1:
    raise SystemExit("Could not uniquely locate Android index sync block")
build_script.write_text(build_source.replace(copy_index, copy_with_js, 1), encoding="utf-8")

if "@tailwindcss/vite" in (root / "vite.config.ts").read_text(encoding="utf-8"):
    raise SystemExit("Tailwind v4 Vite plugin reference remains")
if '@import "tailwindcss"' in css_path.read_text(encoding="utf-8"):
    raise SystemExit("Tailwind v4 CSS import remains")
print("ANDROID5_WEBVIEW45_PATCH=APPLIED")
print("TAILWIND_VERSION=" + pkg["dependencies"]["tailwindcss"])
print("LEGACY_TARGET=Chrome 45")
print("CSS_CUSTOM_PROPERTIES=POSTCSS_TRANSFORM_ENABLED")
