use std::time::Instant;

use pocket_abi::Runner;
use pocket_sandbox::Sandbox;
use pocket_wasmtime::WasmRunner;

fn rss_kb() -> u64 {
    let status = std::fs::read_to_string("/proc/self/status").unwrap();
    status
        .lines()
        .find(|l| l.starts_with("VmRSS"))
        .and_then(|l| l.split_whitespace().nth(1))
        .and_then(|v| v.parse().ok())
        .unwrap_or(0)
}

fn boot(sandbox: &Sandbox, source: &str) -> (std::time::Duration, std::time::Duration) {
    let started = Instant::now();
    let mut runner = WasmRunner::new(Box::new(sandbox.root())).expect("wasm");
    let created = started.elapsed();
    runner.start(source).expect("start");
    let _ = runner.tick(&[]).expect("tick");
    (created, started.elapsed())
}

fn main() {
    let n: usize = std::env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(200);
    let live: usize = std::env::args()
        .nth(2)
        .and_then(|s| s.parse().ok())
        .unwrap_or(0);

    let sandbox = Sandbox::builder().build().expect("sandbox");

    // Warm the module cache and the allocator.
    for _ in 0..20 {
        let _ = boot(&sandbox, "1+1");
    }

    let mut created: Vec<_> = Vec::new();
    let mut full: Vec<_> = Vec::new();
    for _ in 0..n {
        let (c, f) = boot(&sandbox, "let x = [1,2,3].map(n => n * 2); x.length");
        created.push(c);
        full.push(f);
    }
    created.sort();
    full.sort();
    println!(
        "instantiate n={n}: min={:?} median={:?} p90={:?}",
        created[0], created[n / 2], created[n * 9 / 10]
    );
    println!(
        "instantiate+start+run n={n}: min={:?} median={:?} p90={:?}",
        full[0], full[n / 2], full[n * 9 / 10]
    );
    let mut sandboxes: Vec<_> = (0..n)
        .map(|_| {
            let t = Instant::now();
            let s = Sandbox::builder().build().expect("sandbox");
            (t.elapsed(), s)
        })
        .collect();
    sandboxes.sort_by_key(|(d, _)| *d);
    println!("sandbox build n={n}: median={:?} p90={:?}", sandboxes[n / 2].0, sandboxes[n * 9 / 10].0);

    let before = rss_kb();
    let mut runners = Vec::with_capacity(live);
    let started = Instant::now();
    for _ in 0..live {
        let mut runner = WasmRunner::new(Box::new(sandbox.root())).expect("wasm");
        runner.start("1+1").expect("start");
        let _ = runner.tick(&[]).expect("tick");
        runners.push(runner);
    }
    let elapsed = started.elapsed();
    let after = rss_kb();
    println!(
        "live={live}: {:?} to boot, rss {before} KiB -> {after} KiB ({} KiB each)",
        elapsed,
        (after.saturating_sub(before)) / (live.max(1) as u64)
    );
    std::mem::forget(runners);
}
