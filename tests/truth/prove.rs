
// ---- tests/truth/prove.rs, appended to trace.rs by tests/truth/build.sh ----
// TRUTH_PROVE=1: every ray the renderer traces in a normal run (primary rays, every bounce, every sample) is checked
// against the exact ground truth (crate::exact_hit). A ray is right when its hit is the true nearest crossing
// (same_tol) or both miss; rays at truth's own tangent cases (ambiguous) are counted apart.
pub static PROVE_RAYS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub static PROVE_HITS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub static PROVE_AMBIG: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
pub static PROVE_BAD: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
static PROVE_BOXES: std::sync::OnceLock<crate::Boxes> = std::sync::OnceLock::new();
static PROVE_ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
fn prove_on() -> bool {
    *PROVE_ON.get_or_init(|| std::env::var("TRUTH_PROVE").is_ok())
}

/// Checks one traced ray against the truth.
pub fn prove_ray(s: &Packed, o: [f64; 3], d: [f64; 3], t_min: f64, t_max: f64, left: Option<usize>, port: &Option<Hit>) {
    use std::sync::atomic::Ordering::Relaxed;
    if !prove_on() {
        return;
    }
    PROVE_RAYS.fetch_add(1, Relaxed);
    PROVE_HITS.fetch_add(port.is_some() as u64, Relaxed);
    let bx = PROVE_BOXES.get_or_init(|| crate::boxes(s));
    let mut tests = 0u64;
    let truth = crate::exact_hit(s, bx, o, d, t_min, t_max, left, &mut tests);
    let ok = match (port, &truth) {
        (None, None) => true,
        (Some(a), Some(r)) => (a.t - r.t).abs() <= crate::same_tol(r.t, d),
        _ => false,
    };
    if truth.as_ref().map_or(false, |r| r.ambig) {
        PROVE_AMBIG.fetch_add(1, Relaxed);
    } else if !ok {
        PROVE_BAD.fetch_add(1, Relaxed);
        if std::env::var("PROVE_QUIET").is_err() {
            eprintln!("prove: WRONG ray o {:?} d {:?} port {:?} truth {:?}", o, d, port.as_ref().map(|h| h.t), truth.map(|r| r.t));
        }
    }
}

pub fn prove_report() -> bool {
    use std::sync::atomic::Ordering::Relaxed;
    eprintln!("prove: rays {} hits {} wrong {} ambiguous {}", PROVE_RAYS.load(Relaxed), PROVE_HITS.load(Relaxed),
              PROVE_BAD.load(Relaxed), PROVE_AMBIG.load(Relaxed));
    // (a picture of a few hits may have a few unclear ones)
    let unclear = PROVE_AMBIG.load(Relaxed) > 5 + PROVE_HITS.load(Relaxed) / 1000;
    if unclear {
        eprintln!("prove: too many ambiguous rays, they are not checked");
    }
    PROVE_BAD.load(Relaxed) == 0 && !unclear
}

impl Tracer<'_> {
    pub fn hit(&mut self, ray: &Ray, start: Start) -> Option<Hit> {
        let port = self.hit_port(ray, start);
        prove_ray(self.scene, ray.origin.into(), ray.dir.into(), start.t_min, f64::MAX, start.sphere, &port);
        port
    }
}
