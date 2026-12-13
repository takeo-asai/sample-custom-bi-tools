#!/bin/sh
# Copy the browser-ready files we serve out of node_modules into app/static/vendor.
# No bundling or transforming: files are copied as they are.
set -eu
cd "$(dirname "$0")/.."

nm=node_modules
out=app/static/vendor

rm -rf "$out"

# ECharts: the ESM build has no bare imports, so it works without a bundler.
mkdir -p "$out/echarts"
cp "$nm/echarts/dist/echarts.esm.min.mjs" "$nm/echarts/LICENSE" "$nm/echarts/NOTICE" "$out/echarts/"

# DADS (HTML version): global.css plus every component's css/js. Skip stories, tests and VRT.
mkdir -p "$out/dads"
cp "$nm/dads-html/src/global.css" "$nm/dads-html/LICENSE" "$out/dads/"
components="$nm/dads-html/src/components"
find "$components" -type f \( -name '*.css' -o -name '*.js' \) \
  ! -name '*.stories.*' ! -name '*.test.*' ! -name '*.vrt.*' |
  while read -r file; do
    dest="$out/dads/components/${file#"$components"/}"
    mkdir -p "$(dirname "$dest")"
    cp "$file" "$dest"
  done

# Fonts: weights 400 and 700 only (the two DADS uses), woff2 only.
for family in noto-sans-jp noto-sans-mono; do
  src="$nm/@fontsource/$family"
  dest="$out/fonts/$family"
  mkdir -p "$dest/files"
  cp "$src/400.css" "$src/700.css" "$src/LICENSE" "$dest/"
  cp "$src"/files/*-400-normal.woff2 "$src"/files/*-700-normal.woff2 "$dest/files/"
done
