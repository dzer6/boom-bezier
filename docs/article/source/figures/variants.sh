#!/bin/bash
# Builds the renderer as plain Rust (tools/rust-native.sh) and five changed copies that the figures and measurements use:
#   stats   counts what the tiles and the fallback search decide (printed by --ray-stats; two equal passes, so halve sums)
#   noaim   no ray is aimed at a lamp            (lamps: AIMED = 0)
#   indep   independent random numbers           (rng: every pair hashed by itself)
#   fixed   every ray starts to look at t = 0.001 and may hit the sphere it leaves (trace: Start::leaving)
#   patches prints the control points of every body, placed in the world, one patch a line, and stops   (for shapes.py)
# usage: variants.sh OUTDIR   (a new folder; it is emptied)
set -euo pipefail
here=$(cd "$(dirname "$0")/../../../.." && pwd); out=$1; mkdir -p "$out"
OUT="$out/base" "$here/tools/rust-native.sh" host
export RUSTC_BOOTSTRAP=1
build() { rustc --edition 2021 -A warnings -C opt-level=3 -C target-cpu=native "$out/$1/src/main.rs" -o "$out/$1/boom-rustc"; }
copy() { rm -rf "$out/$1"; mkdir -p "$out/$1"; cp -R "$out/base/src" "$out/$1/src"; }
swap() { # FILE OLD NEW: exactly one place
  python3 - "$@" <<'P'
import sys
f, a, b = sys.argv[1:]; s = open(f).read(); assert s.count(a) == 1, (f, a, s.count(a)); open(f, 'w').write(s.replace(a, b))
P
}
copy noaim; swap "$out/noaim/src/shading/lamps.rs" 'const AIMED: f64 = 0.5;' 'const AIMED: f64 = 0.0;'; build noaim
copy fixed; swap "$out/fixed/src/render/trace.rs" \
  'Start { t_min: (CLEARANCE_SCALE * scale + CLEARANCE_COORDINATES * coordinates) / direction.length(), sphere }' \
  '{ let _ = (scale, coordinates, sphere, direction); Start { t_min: 0.001, sphere: None } }'; build fixed
copy indep; swap "$out/indep/src/math/rng.rs" 'let index = scramble(self.sample.reverse_bits(), seed).reverse_bits();' \
  'if true { let s = hash(seed ^ hash(self.sample ^ 0x5bd1_e995)); return [hash(s ^ 1), hash(s ^ 2)].map(|x| x as f64 * (1.0 / 4_294_967_296.0)); }
        let index = scramble(self.sample.reverse_bits(), seed).reverse_bits();'; build indep
copy patches; swap "$out/patches/src/main.rs" '    overrides::apply(&mut built.scene,' '    for object in &built.scene.objects {
        if let scene::world::Shape::Body(body) = &object.shape {
            for patch in &built.scene.forests[body.forest].patches {
                let place = |p: math::vec3::V3| (p * body.place.scale + body.place.center).to_array().map(|x| x.to_string()).join(" ");
                say(&format!("PATCH {}", patch.points().map(place).collect::<Vec<_>>().join(" ")));
            }
        }
    }
    if true { std::process::exit(0) }
    overrides::apply(&mut built.scene,'; build patches
copy stats; t="$out/stats/src/render/trace.rs"
swap "$t" 'Verdict::NoRoot => continue,' 'Verdict::NoRoot => { add(0, 1); continue }'
swap "$t" 'Verdict::OneRoot(s, t) => self.estimates.push(cell.at(s, t)),' 'Verdict::OneRoot(s, t) => { add(1, 1); self.estimates.push(cell.at(s, t)) }'
swap "$t" 'Verdict::Unknown => cell_roots(projected.get_or_insert_with(|| project(patch, ray)), cell, &mut self.estimates),' \
  'Verdict::Unknown => { add(2, 1); cell_roots(projected.get_or_insert_with(|| project(patch, ray)), cell, &mut self.estimates);
                    add(3, self.estimates.is_empty() as u64); add(4, (self.estimates.len() == 1) as u64); add(5, (self.estimates.len() > 1) as u64) }'
cat >> "$t" <<'R'
pub static TILES: [std::sync::atomic::AtomicU64; 8] = [const { std::sync::atomic::AtomicU64::new(0) }; 8];
pub fn add(k: usize, n: u64) { TILES[k].fetch_add(n, std::sync::atomic::Ordering::Relaxed); }
R
r="$out/stats/src/bezier/roots.rs"
swap "$r" '            splits += 1;' '            splits += 1; crate::render::trace::add(6, 1);'
swap "$out/stats/src/app/raystats.rs" '    let units = if paths' '    say(&format!("TILES none/one/unknown, of unknown: 0/1/more estimates, sub-cells searched: {:?}", crate::render::trace::TILES));
    say(&format!("CELLS flat {} parts {} tree-nodes {}", scene.parts.iter().filter(|p| matches!(p.contents, crate::render::packed::Contents::Flat(_))).count(), scene.parts.len(), tree.nodes.len()));
    let units = if paths'
build stats
ls -la "$out"/*/boom-rustc
