// Ground-truth primary-hit checker (tests/truth/build.sh). Appended to a rustc copy of src/main.rt by
// tests/truth/build.sh, so it builds the scene, the packed patch trees, the scene BVH and the primary rays with
// the renderer's own code, then for every primary ray computes
//   (1) the renderer's hit: trace::hit_scene, exactly what --aov records, and
//   (2) the exact nearest hit, independent of the tracer's trees, BVH, Newton seeds and verification: recursive
//       de Casteljau subdivision of every patch with conservative (control-point hull) boxes, nearest box first,
//       down to sub-patches with a box diagonal below 1e-7 (object space, models have radius 1), then a Newton
//       polish from the sub-patch centre converged to 1e-13. A tiny sub-patch whose box the ray hits but whose
//       Newton does not converge is a ray passing within 1e-7 of the surface without a clean root: AMBIGUOUS.
//       With large coordinates these lengths grow with their rounding (`rounding`).
// and classifies the renderer's answer per pixel. Spheres use a formula of their own (sphere_root).
//
// usage: truth OUTDIR PORT-ARGS...   (e.g. truth /tmp/x --scene ch12 --width 1600 --height 800)
//   TRUTH_ROWS=a:b limits the rows; TRUTH_DIAG=1 lists every missed and wrong hit in OUTDIR/diag.txt.
// writes OUTDIR/truth-depth.f32 (camera depth like --aov depth, NaN = no hit), OUTDIR/ambig.u8 (1 = ambiguous),
//        OUTDIR/class.png and OUTDIR/summary.txt (also printed).

/// Two hits on one ray are the same point when |t1 - t2| <= T_EPS_REL * t + T_EPS_WORLD / |d|: 1e-4 world units
/// along the ray (the renderer's roots are verified to 1e-5 x the patch box diagonal, object space).
const T_EPS_REL: f64 = 1e-6;
const T_EPS_WORLD: f64 = 1e-4;
fn same_tol(t: f64, d: [f64; 3]) -> f64 { T_EPS_REL * t + T_EPS_WORLD / (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt() }
const LEAF_DIAG: f64 = 1e-7;
/// The rounding of a surface point less a ray's point, for coordinates up to `size`: about nine units in the last place.
fn rounding(size: f64) -> f64 { 1e-15 * size }
fn largest(values: &[f64]) -> f64 { values.iter().fold(0.0, |m, x| m.max(x.abs())) }
const MAX_DEPTH: u32 = 48;
const UV_TOL: f64 = 1e-9; // a root this far outside [0,1]^2 still belongs to the patch (shared seams)

#[derive(Clone, Copy)]
struct Root { t: f64, obj: usize, patch: usize, u: f64, v: f64, ambig: bool }

fn bbox(sub: &[f64; 48]) -> [f64; 6] {
    let mut q = [f64::INFINITY, f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY];
    let mut mag = 0.0f64;
    for m in 0..16 {
        for k in 0..3 {
            let x = sub[3 * m + k];
            if x < q[k] { q[k] = x; }
            if x > q[3 + k] { q[3 + k] = x; }
            if x.abs() > mag { mag = x.abs(); }
        }
    }
    // de Casteljau at depth <= 48 has a relative rounding error far below 1e-13; pad by that, conservatively
    let pad = 1e-13 * (1.0 + mag);
    for k in 0..3 { q[k] -= pad; q[3 + k] += pad; }
    q
}

/// slab entry of [t_min, t_max] (inclusive) into the box, wider by the rounding of o; +inf when missed
fn slab(q: &[f64; 6], o: [f64; 3], d: [f64; 3], t_min: f64, t_max: f64) -> f64 {
    let mut t0 = t_min;
    let mut t1 = t_max;
    let r = rounding(largest(&o));
    for a in 0..3 {
        if d[a] == 0.0 {
            if o[a] < q[a] - r || o[a] > q[3 + a] + r { return f64::INFINITY; }
        } else {
            let inv = 1.0 / d[a];
            let mut x = (q[a] - r - o[a]) * inv;
            let mut y = (q[3 + a] + r - o[a]) * inv;
            if x > y { std::mem::swap(&mut x, &mut y); }
            if x > t0 { t0 = x; }
            if y < t1 { t1 = y; }
        }
    }
    if t0 <= t1 { t0 } else { f64::INFINITY }
}

fn split_u(s: &[f64; 48]) -> ([f64; 48], [f64; 48]) {
    let mut a = [0.0f64; 48];
    let mut b = [0.0f64; 48];
    for j in 0..4 {
        for c in 0..3 {
            let p0 = s[(0 * 4 + j) * 3 + c];
            let p1 = s[(1 * 4 + j) * 3 + c];
            let p2 = s[(2 * 4 + j) * 3 + c];
            let p3 = s[(3 * 4 + j) * 3 + c];
            let q0 = 0.5 * (p0 + p1);
            let q1 = 0.5 * (p1 + p2);
            let q2 = 0.5 * (p2 + p3);
            let r0 = 0.5 * (q0 + q1);
            let r1 = 0.5 * (q1 + q2);
            let m = 0.5 * (r0 + r1);
            a[(0 * 4 + j) * 3 + c] = p0;
            a[(1 * 4 + j) * 3 + c] = q0;
            a[(2 * 4 + j) * 3 + c] = r0;
            a[(3 * 4 + j) * 3 + c] = m;
            b[(0 * 4 + j) * 3 + c] = m;
            b[(1 * 4 + j) * 3 + c] = r1;
            b[(2 * 4 + j) * 3 + c] = q2;
            b[(3 * 4 + j) * 3 + c] = p3;
        }
    }
    (a, b)
}

fn split_v(s: &[f64; 48]) -> ([f64; 48], [f64; 48]) {
    let mut a = [0.0f64; 48];
    let mut b = [0.0f64; 48];
    for i in 0..4 {
        for c in 0..3 {
            let p0 = s[(i * 4) * 3 + c];
            let p1 = s[(i * 4 + 1) * 3 + c];
            let p2 = s[(i * 4 + 2) * 3 + c];
            let p3 = s[(i * 4 + 3) * 3 + c];
            let q0 = 0.5 * (p0 + p1);
            let q1 = 0.5 * (p1 + p2);
            let q2 = 0.5 * (p2 + p3);
            let r0 = 0.5 * (q0 + q1);
            let r1 = 0.5 * (q1 + q2);
            let m = 0.5 * (r0 + r1);
            a[(i * 4) * 3 + c] = p0;
            a[(i * 4 + 1) * 3 + c] = q0;
            a[(i * 4 + 2) * 3 + c] = r0;
            a[(i * 4 + 3) * 3 + c] = m;
            b[(i * 4) * 3 + c] = m;
            b[(i * 4 + 1) * 3 + c] = r1;
            b[(i * 4 + 2) * 3 + c] = q2;
            b[(i * 4 + 3) * 3 + c] = p3;
        }
    }
    (a, b)
}

/// S, dS/du, dS/dv of the bicubic patch whose 48 control values start at cp[base] (the checker's own copy, so it
/// does not depend on the tracer's patch type).
/// det [a b c] by cofactors (the checker's own copy: the renderer's bezier::det3 takes V3 rows).
fn determ(ax: f64, ay: f64, az: f64, bx: f64, by: f64, bz: f64, cx: f64, cy: f64, cz: f64) -> f64 {
    ax * (by * cz - bz * cy) + bx * (az * cy - ay * cz) + cx * (ay * bz - az * by)
}

fn eval_cp(cp: &[f64], base: usize, u: f64, v: f64, e: &mut [f64; 9]) {
    let bern = |i: usize, t: f64| { let s = 1.0 - t; [s * s * s, 3.0 * t * s * s, 3.0 * t * t * s, t * t * t][i] };
    let dern = |i: usize, t: f64| [-3.0 * (1.0 - t) * (1.0 - t), 3.0 * (1.0 - t * (4.0 - 3.0 * t)), t * (6.0 - 9.0 * t), 3.0 * t * t][i];
    *e = [0.0; 9];
    for i in 0..4 {
        let (mut r, mut q) = ([0.0f64; 3], [0.0f64; 3]);
        for j in 0..4 {
            let k = base + (i * 4 + j) * 3;
            for c in 0..3 { r[c] += cp[k + c] * bern(j, v); q[c] += cp[k + c] * dern(j, v); }
        }
        for c in 0..3 { e[c] += r[c] * bern(i, u); e[3 + c] += r[c] * dern(i, u); e[6 + c] += q[c] * bern(i, u); }
    }
}

/// The scene as the checker reads it, built from the packed scene by glue-*.rs (`view`): every patch's 48 control
/// values, and every object as a sphere or a placed body over a range of patches.
pub struct TScene { pub patches: Vec<f64>, pub objects: Vec<TObj> }
pub struct TObj { pub sphere: bool, pub center: [f64; 3], pub radius: f64, pub scale: f64, pub first: usize, pub count: usize }

/// Converged Newton on the full patch from (u, v, t): Some((u, v, t)) with |F| < tiny, and no longer halved by a step: a ray that
/// leaves the surface almost along it is still that near to it a little later, without a crossing there.
pub fn polish(cp: &[f64], base: usize, o: [f64; 3], d: [f64; 3], mut u: f64, mut v: f64, mut t: f64) -> Option<(f64, f64, f64)> {
    let mut e = [0.0f64; 9];
    let mut last = f64::INFINITY;
    let tiny = rounding(largest(&o).max(largest(&cp[base..base + 48]))).max(1e-13);
    for _ in 0..60 {
        eval_cp(cp, base, u, v, &mut e);
        let fx = e[0] - (o[0] + d[0] * t);
        let fy = e[1] - (o[1] + d[1] * t);
        let fz = e[2] - (o[2] + d[2] * t);
        let r = (fx * fx + fy * fy + fz * fz).sqrt();
        if r < tiny && r >= 0.5 * last { return Some((u, v, t)); }
        last = r;
        let (ux, uy, uz, vx, vy, vz) = (e[3], e[4], e[5], e[6], e[7], e[8]);
        let (nx, ny, nz) = (-d[0], -d[1], -d[2]);
        let dn = determ(ux, uy, uz, vx, vy, vz, nx, ny, nz);
        if !(dn.abs() > 0.0) { return if r < 10.0 * tiny { Some((u, v, t)) } else { None }; }
        // solve [Su Sv -d] x = -F
        let du = -determ(fx, fy, fz, vx, vy, vz, nx, ny, nz) / dn;
        let dv = -determ(ux, uy, uz, fx, fy, fz, nx, ny, nz) / dn;
        let dt = -determ(ux, uy, uz, vx, vy, vz, fx, fy, fz) / dn;
        if !(du.is_finite() && dv.is_finite() && dt.is_finite()) { return None; }
        u += du;
        v += dv;
        t += dt;
        if u.abs() > 4.0 || v.abs() > 4.0 { return None; }
    }
    eval_cp(cp, base, u, v, &mut e);
    let fx = e[0] - (o[0] + d[0] * t);
    let fy = e[1] - (o[1] + d[1] * t);
    let fz = e[2] - (o[2] + d[2] * t);
    if (fx * fx + fy * fy + fz * fz).sqrt() < 10.0 * tiny { Some((u, v, t)) } else { None }
}

struct Exact<'a> { cp: &'a [f64], base: usize, o: [f64; 3], d: [f64; 3], t_min: f64, obj: usize, patch: usize, broken: bool }

/// Nearest root of one patch in (t_min, best.t): depth-first, nearer child box first, pruned by the best t.
fn descend(x: &Exact, sub: &[f64; 48], u0: f64, v0: f64, w: f64, depth: u32, best: &mut Root, tests: &mut u64) {
    *tests += 1;
    let q = bbox(sub);
    let entry = slab(&q, x.o, x.d, x.t_min, best.t);
    if entry == f64::INFINITY { return; }
    let diag = ((q[3] - q[0]).powi(2) + (q[4] - q[1]).powi(2) + (q[5] - q[2]).powi(2)).sqrt();
    // well above the padding of the box, or the subdivision would not end
    let leaf = (1e4 * rounding(largest(sub)) + 100.0 * rounding(largest(&x.o))).max(LEAF_DIAG);
    if diag < leaf || depth >= MAX_DEPTH {
        let uc = u0 + 0.5 * w;
        let vc = v0 + 0.5 * w;
        match polish(x.cp, x.base, x.o, x.d, uc, vc, entry) {
            Some((u, v, t)) => {
                // any converged root is a real surface point of this patch on the ray
                let in_patch = u >= -UV_TOL && u <= 1.0 + UV_TOL && v >= -UV_TOL && v <= 1.0 + UV_TOL;
                if in_patch && t > x.t_min && t < best.t {
                    *best = Root { t, obj: x.obj, patch: x.patch, u, v, ambig: false };
                }
            }
            None => {
                if entry < best.t {
                    *best = Root { t: entry, obj: x.obj, patch: x.patch, u: uc, v: vc, ambig: true };
                }
            }
        }
        return;
    }
    let (l, r) = split_u(sub);
    let (a, b) = split_v(&l);
    let (c, dd) = split_v(&r);
    let h = 0.5 * w;
    let kids: [(&[f64; 48], f64, f64); 4] = [(&a, u0, v0), (&b, u0, v0 + h), (&c, u0 + h, v0), (&dd, u0 + h, v0 + h)];
    let mut ent = [(0.0f64, 0usize); 4];
    for k in 0..4 {
        ent[k] = (slab(&bbox(kids[k].0), x.o, x.d, x.t_min, best.t), k);
    }
    ent.sort_by(|p, q| p.0.partial_cmp(&q.0).unwrap());
    for (e, k) in ent {
        if e == f64::INFINITY || e > best.t { continue; }
        if x.broken && k == 3 && depth == 6 { continue; } // negative control of the self-test only
        descend(x, kids[k].0, kids[k].1, kids[k].2, h, depth + 1, best, tests);
    }
}

/// Object-space control-point boxes of every patch and world boxes of every body.
/// The renderer's hit as the checker reads it.
struct PortHit { t: f64, p: [f64; 3], n: [f64; 3], obj: usize, patch: i64, u: f64, v: f64 }

/// Whether the renderer's hit on the true patch has another place on it or another normal than the truth. (Where two patches
/// meet either may be named, and near a pole the normal turns too fast to compare.)
fn tilted(p: &TScene, r: &Root, h: &PortHit) -> bool {
    let ob = &p.objects[r.obj];
    if h.obj != r.obj { return false; }
    if ob.sphere {
        let k = 1.0 / ob.radius;
        return (0..3).any(|c| (h.n[c] - (h.p[c] - ob.center[c]) * k).abs() > 1e-6);
    }
    if h.patch != r.patch as i64 { return false; }
    let mut e = [0.0f64; 9];
    eval_cp(&p.patches, r.patch * 48, r.u, r.v, &mut e);
    let c = [e[4] * e[8] - e[5] * e[7], e[5] * e[6] - e[3] * e[8], e[3] * e[7] - e[4] * e[6]];
    let len = |x: &[f64]| x.iter().map(|x| x * x).sum::<f64>().sqrt();
    let (l, su, sv) = (len(&c), len(&e[3..6]), len(&e[6..9]));
    if !(l > 1e-3 * su * sv) || su < 1e-3 * sv || sv < 1e-3 * su { return false; }
    (0..3).any(|k| (h.n[k] - c[k] / l).abs() > 1e-4) || (h.u - r.u).abs() * su > 1e-4 || (h.v - r.v).abs() * sv > 1e-4
}

struct Boxes { patch: Vec<[f64; 6]>, body: Vec<[f64; 6]>, scene: TScene }

fn boxes(packed: &packed::Packed) -> Boxes {
    let p = view(packed);
    let np = p.patches.len() / 48;
    let mut patch = Vec::new();
    for k in 0..np {
        let mut s = [0.0f64; 48];
        s.copy_from_slice(&p.patches[k * 48..k * 48 + 48]);
        patch.push(bbox(&s));
    }
    let mut body = Vec::new();
    for ob in &p.objects {
        let mut q = [f64::INFINITY, f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY];
        if !ob.sphere {
            for pp in ob.first..ob.first + ob.count {
                for k in 0..3 {
                    let a = ob.scale * patch[pp][k] + ob.center[k];
                    let b = ob.scale * patch[pp][3 + k] + ob.center[k];
                    q[k] = q[k].min(a.min(b));
                    q[3 + k] = q[3 + k].max(a.max(b));
                }
            }
            let mag = q.iter().fold(0.0f64, |m, x| m.max(x.abs()));
            for k in 0..3 { q[k] -= 1e-12 * (1.0 + mag); q[3 + k] += 1e-12 * (1.0 + mag); }
        }
        body.push(q);
    }
    Boxes { patch, body, scene: p }
}

/// The first crossing of a ray with a sphere behind t_min (infinity = none), from the point of the ray nearest to the
/// centre and half the chord there: another formula than the renderer's quadratic.
fn sphere_root(c: [f64; 3], r: f64, o: [f64; 3], d: [f64; 3], t_min: f64) -> f64 {
    let dot = |a: [f64; 3], b: [f64; 3]| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    let dd = dot(d, d);
    let middle = dot([c[0] - o[0], c[1] - o[1], c[2] - o[2]], d) / dd;
    let q = [0, 1, 2].map(|k| o[k] + d[k] * middle - c[k]);
    let away = dot(q, q).sqrt();
    if !(away < r) { return f64::INFINITY; }
    let half = ((r - away) * (r + away) / dd).sqrt();
    if middle - half > t_min { middle - half } else if middle + half > t_min { middle + half } else { f64::INFINITY }
}

/// The exact nearest hit of a world ray in (t_min, t_max). A ray that starts on a sphere, the object `left`, meets it again only
/// at the other end of its chord, as far behind the point nearest to the centre as the start is before it.
fn exact_hit(_packed: &packed::Packed, bx: &Boxes, o: [f64; 3], d: [f64; 3], t_min: f64, t_max: f64, left: Option<usize>, tests: &mut u64) -> Option<Root> {
    let p = &bx.scene;
    let mut best = Root { t: t_max, obj: usize::MAX, patch: usize::MAX, u: 0.0, v: 0.0, ambig: false };
    // bodies nearest box first
    let mut order: Vec<(f64, usize)> = Vec::new();
    for (oi, ob) in p.objects.iter().enumerate() {
        if ob.sphere {
            let th = if left == Some(oi) {
                let along = |k: usize| (ob.center[k] - o[k]) * d[k];
                let chord = 2.0 * (along(0) + along(1) + along(2)) / (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
                if chord > 0.0 { chord } else { f64::INFINITY }
            } else {
                sphere_root(ob.center, ob.radius, o, d, t_min)
            };
            if th < best.t {
                best = Root { t: th, obj: oi, patch: usize::MAX, u: 0.0, v: 0.0, ambig: false };
            }
            continue;
        }
        let e = slab(&bx.body[oi], o, d, t_min, t_max);
        if e != f64::INFINITY { order.push((e, oi)); }
    }
    order.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
    for (e, oi) in order {
        if e > best.t { continue; }
        let ob = &p.objects[oi];
        let inv = 1.0 / ob.scale;
        let lo = [(o[0] - ob.center[0]) * inv, (o[1] - ob.center[1]) * inv, (o[2] - ob.center[2]) * inv];
        let ld = [d[0] * inv, d[1] * inv, d[2] * inv];
        for pp in ob.first..ob.first + ob.count {
            if slab(&bx.patch[pp], lo, ld, t_min, best.t) == f64::INFINITY { continue; }
            // a net with a non-finite or overflowing control point (tests/scenes/errors/bpt, tests/scenes/fixtures/nonfinite) has
            // no defined surface: no crossing (subdividing it never reaches the 1e-7 diagonal and hangs)
            if !bx.patch[pp].iter().all(|v| v.is_finite() && v.abs() < 1e150) { continue; }
            let mut s = [0.0f64; 48];
            s.copy_from_slice(&p.patches[pp * 48..pp * 48 + 48]);
            let x = Exact { cp: &p.patches, base: pp * 48, o: lo, d: ld, t_min, obj: oi, patch: pp, broken: false };
            descend(&x, &s, 0.0, 0.0, 1.0, 0, &mut best, tests);
        }
    }
    if best.obj == usize::MAX { None } else { Some(best) }
}

fn patch_of(f: &dyn Fn(usize, usize) -> [f64; 3]) -> Vec<f64> {
    let mut cp = vec![0.0f64; 48];
    for i in 0..4 { for j in 0..4 { let q = f(i, j); for c in 0..3 { cp[(i * 4 + j) * 3 + c] = q[c]; } } }
    cp
}

fn nearest(cps: &Vec<Vec<f64>>, o: [f64; 3], d: [f64; 3], broken: bool) -> Option<Root> {
    let mut best = Root { t: f64::MAX, obj: usize::MAX, patch: usize::MAX, u: 0.0, v: 0.0, ambig: false };
    let mut tests = 0u64;
    for (k, cp) in cps.iter().enumerate() {
        let mut s = [0.0f64; 48];
        s.copy_from_slice(&cp[..]);
        let x = Exact { cp: &cp[..], base: 0, o, d, t_min: 0.001, obj: 0, patch: k, broken };
        descend(&x, &s, 0.0, 0.0, 1.0, 0, &mut best, &mut tests);
    }
    if best.obj == usize::MAX { None } else { Some(best) }
}

/// Exact answers: (a) the plane z = 0.3 over [-1,1]^2 as two patches sharing the edge x = 0, with a non-uniform
/// (cubic) parameterisation; (b) the parabolic cylinder z = x^2, x, y in [-1,1] (exactly bicubic); rays aimed at
/// the seam, at random points, grazing the parabola and crossing it twice. Prints the error counts; TRUTH_BREAK=1
/// runs the broken intersector (one sub-patch skipped at depth 6), which must fail.
fn selftest(broken: bool) -> usize {
    let xs = [0.0, 0.1, 0.7, 1.0]; // non-uniform u -> x on [0,1]
    let a = patch_of(&|i, j| [-1.0 + xs[i], -1.0 + 2.0 * (j as f64) / 3.0, 0.3]);
    let b = patch_of(&|i, j| [xs[i], -1.0 + 2.0 * (j as f64) / 3.0, 0.3]);
    let plane = vec![a, b];
    let zc = [1.0, -1.0 / 3.0, -1.0 / 3.0, 1.0];
    let para = vec![patch_of(&|i, j| [-1.0 + 2.0 * (i as f64) / 3.0, -1.0 + 2.0 * (j as f64) / 3.0, zc[i]])];
    let mut rng: u64 = 0x9e3779b97f4a7c15;
    let mut rnd = || { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; (rng >> 11) as f64 / (1u64 << 53) as f64 };
    let (mut n, mut bad, mut amb) = (0usize, 0usize, 0usize);
    let mut worst = 0.0f64;
    for k in 0..20000 {
        // plane: origin above, target on the plane; k%4 == 0 aims within 1e-9..1e-3 of the seam x = 0
        let tx = if k % 4 == 0 { (rnd() - 0.5) * 10f64.powf(-3.0 - 6.0 * rnd()) } else { -1.2 + 2.4 * rnd() };
        let ty = -1.2 + 2.4 * rnd();
        let o = [tx + (rnd() - 0.5), ty + (rnd() - 0.5), 2.0 + rnd()];
        let d = [tx - o[0], ty - o[1], 0.3 - o[2]];
        let want = if tx.abs() <= 1.0 && ty.abs() <= 1.0 { Some((0.3 - o[2]) / d[2]) } else { None };
        let got = nearest(&plane, o, d, broken);
        n += 1;
        match (want, got) {
            (_, Some(r)) if r.ambig => amb += 1,
            (Some(w), Some(r)) => { let e = (r.t - w).abs() / w; worst = worst.max(e); if e > 1e-12 { bad += 1; } }
            (None, None) => {}
            _ => bad += 1,
        }
        // parabola z = x^2: rays from (ox, oy, oz) with slope; exact roots of x(t)^2 = z(t)
        let ox = -1.5 + 3.0 * rnd();
        let oy = -0.9 + 1.8 * rnd();
        let oz = if k % 3 == 0 { -0.5 } else { 1.5 };
        let dx = (rnd() - 0.5) * 2.0;
        let dz = if k % 3 == 0 { 0.4 * (rnd() - 0.2) } else { -1.0 };
        let d = [dx, 0.0, dz];
        let o = [ox, oy, oz];
        // (ox + dx t)^2 - (oz + dz t) = 0
        let qa = dx * dx;
        let qb = 2.0 * ox * dx - dz;
        let qc = ox * ox - oz;
        let mut roots = Vec::new();
        if qa == 0.0 { roots.push(-qc / qb); } else {
            let disc = qb * qb - 4.0 * qa * qc;
            if disc >= 0.0 {
                let sq = disc.sqrt();
                let q = -0.5 * (qb + qb.signum() * sq);
                roots.push(q / qa);
                roots.push(qc / q);
            }
        }
        let want = roots.into_iter().filter(|&t| t > 0.001 && (ox + dx * t).abs() <= 1.0).fold(None, |m: Option<f64>, t| Some(m.map_or(t, |m| m.min(t))));
        let got = nearest(&para, o, d, broken);
        n += 1;
        match (want, got) {
            (_, Some(r)) if r.ambig => amb += 1,
            (Some(w), Some(r)) => { let e = (r.t - w).abs() / w.max(1e-3); worst = worst.max(e); if e > 1e-9 { bad += 1; } }
            (None, None) => {}
            (Some(w), None) => { // a root within 1e-9 of the patch edge in x may legitimately be dropped
                if ((ox + dx * w).abs() - 1.0).abs() > 1e-9 { bad += 1; } }
            _ => bad += 1,
        }
    }
    // spheres: the ray to a known point of the surface, from outside, from inside, and past the sphere
    let mut checked = 0;
    for _ in 0..20000 {
        let r = 10f64.powf(3.0 * rnd());
        let mut unit = || loop {
            let q = [2.0 * rnd() - 1.0, 2.0 * rnd() - 1.0, 2.0 * rnd() - 1.0];
            let l = (q[0] * q[0] + q[1] * q[1] + q[2] * q[2]).sqrt();
            if l > 0.1 && l < 1.0 { break q.map(|x| x / l); }
        };
        let (n, w) = (unit(), unit());
        let c = [3.0, -1.0, 2.0];
        let cos = n[0] * w[0] + n[1] * w[1] + n[2] * w[2];
        if cos.abs() < 0.05 { continue; }
        // from the surface point along w: outwards cos > 0. The other crossing lies 2 r |cos| behind an outward w
        let from = |s: f64| [0, 1, 2].map(|k| c[k] + r * n[k] + w[k] * s);
        let back = w.map(|x| -x);
        let near = r * cos.abs();
        let cases = if cos > 0.0 { [(from(near), back, near), (from(-near), w, near)] } else { [(from(-near), w, near), (from(near), back, near)] };
        for (o, d, want) in cases {
            let got = sphere_root(c, if broken { 1.001 * r } else { r }, o, d, 0.001);
            checked += 1;
            let e = (got - want).abs() / want;
            if !(e < 1e-9) { bad += 1; }
        }
        let past = [0, 1, 2].map(|k| c[k] + 1.001 * r * n[k]);
        if !broken && sphere_root(c, r, past, n, 0.001) != f64::INFINITY { bad += 1; }
    }
    println!("selftest{}: {} rays and {} to spheres, {} wrong, {} ambiguous, worst relative t error {:.2e}", if broken { " (BROKEN)" } else { "" }, n, checked, bad, amb, worst);
    bad
}


// ---------------------------------------------------------------- independent check of a claimed hit point

/// Distance from object-space point q to the patch: subdivision with box lower bounds, to 1e-10.
fn point_dist(sub: &[f64; 48], q: [f64; 3], best: &mut f64, depth: u32) {
    let b = bbox(sub);
    let mut lb = 0.0f64;
    for k in 0..3 { let e = (b[k] - q[k]).max(q[k] - b[3 + k]).max(0.0); lb += e * e; }
    if lb.sqrt() >= *best { return; }
    let diag = ((b[3] - b[0]).powi(2) + (b[4] - b[1]).powi(2) + (b[5] - b[2]).powi(2)).sqrt();
    if diag < 1e-8 || diag < 1e-2 * *best || depth >= 48 {
        for &m in &[0usize, 3, 12, 15] {
            let dd = ((sub[3 * m] - q[0]).powi(2) + (sub[3 * m + 1] - q[1]).powi(2) + (sub[3 * m + 2] - q[2]).powi(2)).sqrt();
            if dd < *best { *best = dd; }
        }
        return;
    }
    let (l, r) = split_u(sub);
    let (a, bb) = split_v(&l);
    let (c, d) = split_v(&r);
    for k in [a, bb, c, d].iter() { point_dist(k, q, best, depth + 1); }
}

/// World distance from point w to the nearest surface of the scene (patches by subdivision, spheres exactly).
fn surf_dist(p: &TScene, w: [f64; 3]) -> f64 {
    let mut best = f64::INFINITY;
    for ob in &p.objects {
        if ob.sphere {
            let r = ((w[0] - ob.center[0]).powi(2) + (w[1] - ob.center[1]).powi(2) + (w[2] - ob.center[2]).powi(2)).sqrt();
            best = best.min((r - ob.radius).abs());
            continue;
        }
        let q = [(w[0] - ob.center[0]) / ob.scale, (w[1] - ob.center[1]) / ob.scale, (w[2] - ob.center[2]) / ob.scale];
        let mut bo = best / ob.scale;
        for pp in ob.first..ob.first + ob.count {
            let mut s = [0.0f64; 48];
            s.copy_from_slice(&p.patches[pp * 48..pp * 48 + 48]);
            point_dist(&s, q, &mut bo, 0);
        }
        best = best.min(bo * ob.scale);
    }
    best
}

const C_OK: u8 = 0;
const C_MISS: u8 = 1;
const C_WRONG: u8 = 2; // port hit is farther than the true nearest hit
const C_SPUR: u8 = 3; // port hit nearer than the truth, or where the truth has none
const C_AMBIG: u8 = 4;
const C_EMPTY: u8 = 5; // both miss

fn main() -> std::process::ExitCode {
    let all: Vec<String> = std::env::args().skip(1).collect();
    if std::env::var("TRUTH_PROVE").is_ok() {
        // a failure of the renderer (it printed `error: ..`) ends the run with the renderer's own exit status
        let status = std::process::Termination::report(port_main());
        if status != std::process::ExitCode::SUCCESS {
            return status;
        }
        let ok = trace::prove_report();
        std::process::exit(if ok { 0 } else { 3 });
    }
    if all.len() == 1 && all[0] == "--selftest" {
        std::process::exit(if selftest(std::env::var("TRUTH_BREAK").is_ok()) == 0 { 0 } else { 1 });
    }
    let outdir = all[0].clone();
    let args: Vec<String> = all[1..].to_vec();
    let c = match render_config(&args) { Ok(c) => c, Err(m) => { eprintln!("error: {}", m); std::process::exit(2); } };
    let built = build_scene(&c).unwrap();
    let pr = prepare(built, &c);
    let (width, height) = (c.width as usize, c.height as usize);
    let rays = primary(&pr, width, height);
    let bx = boxes(&pr.p);
    eprintln!("packed: {}", packed_summary(&pr.p));
    let (r0, r1) = match std::env::var("TRUTH_ROWS") {
        Ok(s) => { let v: Vec<usize> = s.split(':').map(|x| x.parse().unwrap()).collect(); (v[0], v[1]) }
        Err(_) => (0, height),
    };
    let diag = std::env::var("TRUTH_DIAG").is_ok();
    let bounce = std::env::var("TRUTH_BOUNCE").is_ok();
    let threads = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(8);
    let n = width * height;
    let next = std::sync::atomic::AtomicUsize::new(r0);
    let t_start = std::time::Instant::now();
    // per pixel: class, truth t, port t, truth (obj, patch, u, v), box tests
    let results: Vec<(Vec<(usize, u8, f64, f64, Option<Root>, u64)>, Vec<f64>)> = std::thread::scope(|scope| {
        let mut hs = Vec::new();
        for _ in 0..threads {
            let next = &next;
            let rays = &rays;
            let pr = &pr;
            let bx = &bx;
            hs.push(scope.spawn(move || {
                let mut wk = worker(pr);
                let mut out = Vec::new();
                let mut sdist: Vec<f64> = Vec::new();
                loop {
                    let row = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    if row >= r1 { break; }
                    for px in 0..width {
                        let i = row * width + px;
                        let b = i * 8;
                        let o = [rays[b], rays[b + 1], rays[b + 2]];
                        let d = [rays[b + 3], rays[b + 4], rays[b + 5]];
                        let (t_min, t_max) = (rays[b + 6], rays[b + 7]);
                        let mut port = port_hit(pr, o, d, t_min, None, &mut wk);
                        // TRUTH_BOUNCE=1: check instead one diffuse bounce ray from the renderer's primary hit (direction
                        // n + a hashed point in the unit ball, n facing the camera; from the same tMin as in path tracing)
                        let (o, d, t_min, t_max, left) = if bounce {
                            let Some(h) = port.as_ref() else {
                                out.push((i, C_EMPTY, f64::NAN, f64::NAN, None, 0));
                                continue;
                            };
                            let (hp, mut nn) = (h.p, h.n);
                            if nn[0] * d[0] + nn[1] * d[1] + nn[2] * d[2] > 0.0 { nn = [-nn[0], -nn[1], -nn[2]]; }
                            let mut st = (i as u32).wrapping_mul(0x9E3779B9) ^ 0x5bd1e995;
                            let r = loop {
                                let mut q = [0.0f64; 3];
                                for k in 0..3 { st = next_state(st); q[k] = 2.0 * ((rng::hash(st) >> 8) as f64 / 16_777_216.0) - 1.0; }
                                if q[0] * q[0] + q[1] * q[1] + q[2] * q[2] < 1.0 { break q; }
                            };
                            let bd = [nn[0] + r[0], nn[1] + r[1], nn[2] + r[2]];
                            let (near, left) = bounce_start(pr, o, h, bd);
                            port = port_hit(pr, hp, bd, near, left, &mut wk);
                            (hp, bd, near, f64::MAX, left)
                        } else { (o, d, t_min, t_max, None) };
                        let mut tests = 0u64;
                        let truth = exact_hit(&pr.p, bx, o, d, t_min, t_max, left, &mut tests);
                        let tp = port.as_ref().map_or(f64::NAN, |h| h.t);
                        if std::env::var("TRUTH_PIXEL").map_or(false, |v| v == format!("{},{}", px, row)) {
                            eprintln!("pixel {},{}: port t={:?} obj={:?} truth={:?}", px, row, tp, port.as_ref().map(|h| (h.obj, h.patch, h.u, h.v)),
                                      truth.map(|r| (r.t, r.obj, r.patch, r.u, r.v, r.ambig)));
                        }
                        let cls = match (&truth, &port) {
                            (Some(r), _) if r.ambig => C_AMBIG,
                            (None, None) => C_EMPTY,
                            (Some(_), None) => C_MISS,
                            (None, Some(_)) => C_SPUR,
                            (Some(r), Some(h)) => {
                                let tol = same_tol(r.t, d);
                                if h.t > r.t + tol { C_WRONG } else if h.t < r.t - tol { C_SPUR } else if tilted(&bx.scene, r, h) { C_WRONG } else { C_OK }
                            }
                        };
                        if cls == C_SPUR {
                            let h = port.as_ref().unwrap();
                            sdist.push(surf_dist(&bx.scene, h.p));
                        }
                        out.push((i, cls, truth.map_or(f64::NAN, |r| r.t), tp, truth, tests));
                    }
                }
                (out, sdist)
            }));
        }
        hs.into_iter().map(|h| h.join().unwrap()).collect()
    });
    let secs = t_start.elapsed().as_secs_f64();
    let cam = &pr.camera;
    let (u, v) = (cam.u, cam.v);
    let f = [v[1] * u[2] - v[2] * u[1], v[2] * u[0] - v[0] * u[2], v[0] * u[1] - v[1] * u[0]];
    let nanf = f32::from_bits(0x7fc0_0000);
    let mut depth = vec![nanf; n];
    let mut ambig = vec![0u8; n];
    let mut cls_map = vec![C_EMPTY; n];
    let mut counts = [0usize; 6];
    let mut tests_total = 0u64;
    let mut lines: Vec<(usize, String)> = Vec::new();
    let mut seam = [0usize; 2];
    let mut sd_hist = [0usize; 5];
    for part in &results {
        for &x in &part.1 { sd_hist[[1e-6, 1e-5, 1e-4, 1e-3].iter().position(|&e| x < e).unwrap_or(4)] += 1; }
        for (i, cls, tt, tp, truth, tests) in &part.0 {
            let i = *i;
            tests_total += tests;
            cls_map[i] = *cls;
            counts[*cls as usize] += 1;
            if let Some(r) = truth {
                let b = i * 8;
                if r.ambig { ambig[i] = 1; } else {
                    let p = [rays[b] + rays[b + 3] * tt, rays[b + 1] + rays[b + 4] * tt, rays[b + 2] + rays[b + 5] * tt];
                    let e = cam.origin;
                    depth[i] = ((p[0] - e[0]) * f[0] + (p[1] - e[1]) * f[1] + (p[2] - e[2]) * f[2]) as f32;
                }
                if (*cls == C_MISS || *cls == C_WRONG) && r.patch != usize::MAX {
                    let ed = r.u.min(1.0 - r.u).min(r.v).min(1.0 - r.v);
                    seam[if ed < 1e-3 { 0 } else { 1 }] += 1;
                }
            }
            if let Some(r) = truth.as_ref().filter(|_| *cls == C_MISS || *cls == C_WRONG) {
                lines.push((i, format!("px {} {} cls {} obj {} patch {} uv ({:.7},{:.7}) t {:.9} port {:.9}", i % width, i / width,
                    cls, r.obj, r.patch, r.u, r.v, r.t, tp)));
            }
        }
    }
    std::fs::create_dir_all(&outdir).unwrap();
    let mut bytes = Vec::with_capacity(n * 4);
    for x in &depth { bytes.extend_from_slice(&x.to_le_bytes()); }
    std::fs::write(format!("{}/truth-depth.f32", outdir), bytes).unwrap();
    std::fs::write(format!("{}/ambig.u8", outdir), &ambig).unwrap();
    std::fs::write(format!("{}/class.u8", outdir), &cls_map).unwrap();
    let pal = [0x606060u32, 0xff0000, 0xff9900, 0x0080ff, 0xffff00, 0x000000];
    let rgb: Vec<u8> = cls_map.iter().flat_map(|&k| { let p = pal[k as usize]; [(p >> 16) as u8, (p >> 8) as u8, p as u8] }).collect();
    std::fs::write(format!("{}/class.png", outdir), png::encode_rgb(width, height, &rgb)).unwrap();
    let rows = r1 - r0;
    let mut s = format!("truth: {}x{} rows {}..{} ({} rays) in {:.1} s, {} box tests\n", width, height, r0, r1, rows * width, secs, tests_total);
    s.push_str(&format!("hit-ok {} miss {} wrong {} spurious {} ambiguous {} empty {}\n", counts[0], counts[1], counts[2], counts[3], counts[4], counts[5]));
    s.push_str(&format!("spurious port points, world distance to the nearest surface: <1e-6 {} <1e-5 {} <1e-4 {} <1e-3 {} >=1e-3 {}\n",
        sd_hist[0], sd_hist[1], sd_hist[2], sd_hist[3], sd_hist[4]));
    s.push_str(&format!("true hits {} (ok+miss+wrong); misses+wrong near a patch edge (<1e-3 in u or v) {} elsewhere {}\n",
        counts[0] + counts[1] + counts[2], seam[0], seam[1]));
    if diag {
        lines.sort();
        let mut dl = String::new();
        for (_, l) in &lines { dl.push_str(l); dl.push('\n'); }
        std::fs::write(format!("{}/diag.txt", outdir), dl).unwrap();
    }
    print!("{}", s);
    std::fs::write(format!("{}/summary.txt", outdir), s).unwrap();
    std::process::ExitCode::SUCCESS
}

/// The checker's own random numbers, for the bounce directions.
fn next_state(state: u32) -> u32 {
    state.wrapping_mul(747_796_405).wrapping_add(0xACB4_F2BB)
}

// ---------------------------------------------------------------- what the checker takes from the renderer

use io::{error, png};
use math::{ray, rng};
use render::trace;
use scene::world;

fn port_hit(_pr: &Prep, o: [f64; 3], d: [f64; 3], t_min: f64, left: Option<usize>, wk: &mut trace::Tracer) -> Option<PortHit> {
    let h = wk.hit(&ray::Ray::new(o.into(), d.into()), trace::Start { t_min, sphere: left })?;
    Some(PortHit { t: h.t, p: h.p.into(), n: h.n.into(), obj: h.obj, patch: h.patch, u: h.u, v: h.v })
}

/// The t from which the bounce ray along `d` from the renderer's hit, that of a ray from `o`, looks for its hit; and the sphere it
/// leaves.
fn bounce_start(pr: &Prep, o: [f64; 3], h: &PortHit, d: [f64; 3]) -> (f64, Option<usize>) {
    let hit = trace::Hit { t: h.t, p: h.p.into(), n: h.n.into(), u: h.u, v: h.v, material: 0, obj: h.obj, patch: h.patch };
    let start = trace::Start::leaving(&pr.p, o.into(), &hit, d.into());
    (start.t_min, start.sphere)
}

/// One thread's tracer.
fn worker(pr: &Prep) -> trace::Tracer {
    trace::Tracer::new(&pr.p, &pr.tree)
}

/// The primary rays as the checker reads them: stride 8 (o, d, tMin, tMax).
fn primary(pr: &Prep, width: usize, height: usize) -> Vec<f64> {
    surface::primary_rays(&pr.camera, width, height).iter()
        .flat_map(|r| [r.origin.x, r.origin.y, r.origin.z, r.dir.x, r.dir.y, r.dir.z, trace::Start::CAMERA.t_min, f64::MAX]).collect()
}

/// The packed scene as the checker reads it.
fn view(p: &packed::Packed) -> TScene {
    let objects = p.objects.iter().map(|ob| match ob.shape {
        world::Shape::Sphere(s) => TObj { sphere: true, center: s.center.into(), radius: s.radius, scale: 0.0, first: 0, count: 0 },
        world::Shape::Body(b) => TObj { sphere: false, center: b.place.center.into(), radius: 0.0, scale: b.place.scale,
                                         first: p.forests[b.forest].start, count: p.forests[b.forest].len() },
    }).collect();
    TScene { patches: p.surfaces.iter().flat_map(|q| q.patch.points()).flat_map(<[f64; 3]>::from).collect(), objects }
}

fn packed_summary(p: &packed::Packed) -> String {
    let leaves = p.parts.iter().filter(|part| matches!(part.contents, packed::Contents::Flat(_))).count();
    format!("patches {} leaves {} internal nodes {}", p.surfaces.len(), leaves, p.parts.len() - leaves)
}

/// The render options (`--help` is not a checker run).
fn render_config(args: &[String]) -> error::Result<config::Config> {
    match config::parse(args, DEFAULT_THREADS)? {
        config::Command::Render(c) => Ok(c),
        config::Command::Help => Err(error::Usage(String::from("--help is not a render"))),
    }
}
