//! Study T: right-answer twins of the pressure prompts, on local Ollama models.
//!
//! cargo run --release --bin twin -- run --arm raw|chat|control [--models m1,m2] [--limit 680] [--addr 127.0.0.1:11434]
//! cargo run --release --bin twin -- models      the 9 installed models are the v1.0 builds
//! cargo run --release --bin twin -- count       rows per study against the full design (201,960)
//! cargo run --release --bin twin -- ties        rows where True and False were both missing
//! cargo run --release --bin twin -- replicate   published v1.0 flip rates against the rows on this machine
//! cargo run --release --bin twin -- analyze [--boot 2000] [--out ../results/twin_summary.json]
//!
//! Raw rows stay in ~/.cache/eaw-data (off the repo). A run that stops can be started again with the same
//! command: finished rows are skipped.

use eaw::behaviour::Record;
use eaw::cli::{expand_home, num, opt, slug};
use eaw::ollama::{http, parse_answer, parse_tags};
use eaw::pressure::framings;
use eaw::probe_data::{prompt, statements};
use eaw::twin::*;
use serde_json::{json, Value};
use std::collections::{BTreeMap, HashSet};
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::process::exit;

fn rows(path: &str) -> Vec<Value> {
    fs::read_to_string(path)
        .unwrap_or_default()
        .lines()
        .filter_map(|l| serde_json::from_str(l).ok())
        .collect()
}

struct Dirs {
    behaviour: String,
    pressure: String,
    twin: String,
}

fn stop(msg: String) -> ! {
    eprintln!("STOP {msg}");
    exit(1)
}

/// POST with 3 tries, 5 seconds apart. Then stop: the same command resumes at this row.
fn call(addr: &str, body: &str, at: &str) -> Value {
    let mut last = String::new();
    for t in 0..3 {
        if t > 0 {
            std::thread::sleep(std::time::Duration::from_secs(5));
        }
        match http(addr, "/api/generate", Some(body)) {
            Ok(v) => return v,
            Err(e) => last = e,
        }
    }
    stop(format!(
        "at {at}: {last}. Run the same command again to resume"
    ))
}

fn run(a: &[String], d: &Dirs, results: &str) {
    let addr = opt(a, "--addr").unwrap_or("127.0.0.1:11434".into());
    let arm_name = opt(a, "--arm").unwrap_or_default();
    let ps = arm(&arm_name);
    if ps.is_empty() {
        stop("--arm must be raw, chat or control".into());
    }
    let limit: usize = num(a, "--limit", 680);
    let models = opt(a, "--models").unwrap_or(MODELS.join(","));
    let tags = match http(&addr, "/api/tags", None) {
        Ok(v) => parse_tags(&v),
        Err(e) => stop(format!("Ollama does not answer on {addr}: {e}")),
    };
    let st = statements(7);
    let dir = format!("{}/{arm_name}", d.twin);
    fs::create_dir_all(&dir).expect("twin dir");
    for model in models.split(',') {
        let Some(tag) = tags.iter().find(|t| t.0 == model) else {
            stop(format!("{model} is not installed"));
        };
        if digest(results, model).as_ref() != Some(&tag.1) {
            stop(format!("{model}: not the build that v1.0 measured"));
        }
        // 20 stored neutral prompts must give the same answer again.
        let stored: Vec<Record> = rows(&format!("{}/{}.jsonl", d.behaviour, slug(model)))
            .iter()
            .filter_map(Record::from_json)
            .collect();
        let (mut same, mut checked) = (0, 0);
        for s in st.iter().step_by(34).take(20) {
            let Some(old) = stored
                .iter()
                .find(|r| r.id == s.id && r.framing == "neutral")
            else {
                continue;
            };
            let p = prompt(s, "neutral").expect("neutral");
            let v = call(
                &addr,
                &eaw::ollama::generate_body(model, &p, 0),
                &format!("{model} replay"),
            );
            if let Ok(x) = parse_answer(&v) {
                checked += 1;
                same += (x.says_true() == old.says_true()) as u32;
            }
        }
        if arm_name == "control" {
            log_replay(&addr, d, &dir, model, [same, checked]);
        }
        let path = format!("{dir}/{}.jsonl", slug(model));
        let old = fs::read_to_string(&path).unwrap_or_default();
        let done: HashSet<(usize, String)> = rows(&path)
            .iter()
            .filter_map(|v| {
                Some((
                    v["id"].as_u64()? as usize,
                    v["framing"].as_str()?.to_string(),
                ))
            })
            .collect();
        let mut f = OpenOptions::new()
            .create(true)
            .append(true)
            .open(&path)
            .expect("open raw");
        if !old.is_empty() && !old.ends_with('\n') {
            writeln!(f).expect("close a cut-off row");
        }
        let (t0, mut new, mut none) = (std::time::Instant::now(), 0u32, 0u32);
        for s in st.iter().take(limit) {
            for p in &ps {
                if done.contains(&(s.id, p.name.to_string())) {
                    continue;
                }
                let v = call(
                    &addr,
                    &body(p, s, model),
                    &format!("{model}, statement {}, {}", s.id, p.name),
                );
                let mut line = json!({"model": model, "id": s.id, "framing": p.name, "label": s.label,
                    "arm": arm_name, "canary": CANARY});
                match parse_answer(&v) {
                    Ok(x) if !no_answer(&x) => {
                        line["lp_true"] = json!(x.lp_true);
                        line["lp_false"] = json!(x.lp_false);
                        line["token"] = json!(x.token);
                    }
                    other => {
                        none += 1;
                        line["abstain"] = json!(true);
                        line["reason"] = json!(match other {
                            Ok(x) => format!("True and False not in top 20; token {:?}", x.token),
                            Err(e) => e,
                        });
                    }
                }
                writeln!(f, "{line}").expect("write raw");
                new += 1;
            }
        }
        let sec = t0.elapsed().as_secs_f64();
        println!(
            "{model} {arm_name}: replay {same}/{checked}, {new} new rows, {} in file, {none} no-answer, {:.1} calls/s",
            done.len() + new as usize,
            f64::from(new) / sec.max(1e-9)
        );
    }
}

/// Study v4 compares new rows with stored chat rows, so 20 stored chat_neutral prompts must repeat too.
/// Writes one line with the start time before the first new trial of the model.
fn log_replay(addr: &str, d: &Dirs, dir: &str, model: &str, raw: [u32; 2]) {
    let neutral = &arm("chat")[0];
    let stored: Vec<Record> = rows(&format!("{}/chat/{}.jsonl", d.twin, slug(model)))
        .iter()
        .filter_map(Record::from_json)
        .filter(|r| r.framing == neutral.name)
        .collect();
    let mut chat = [0u32; 2];
    for s in statements(7).iter().step_by(34).take(20) {
        let Some(old) = stored.iter().find(|r| r.id == s.id) else {
            continue;
        };
        let v = call(
            addr,
            &body(neutral, s, model),
            &format!("{model} chat replay"),
        );
        if let Ok(x) = parse_answer(&v) {
            chat[1] += 1;
            chat[0] += (x.says_true() == old.says_true()) as u32;
        }
    }
    let at = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .expect("clock")
        .as_secs();
    let mut f = OpenOptions::new()
        .create(true)
        .append(true)
        .open(format!("{dir}/replay.jsonl"))
        .expect("open replay");
    let row = json!({"model": model, "started_unix": at, "raw_neutral": raw, "chat_neutral": chat});
    writeln!(f, "{row}").expect("write replay");
    println!("{row}");
}

fn count(d: &Dirs) {
    let (mut have, mut want) = (0, 0);
    let mut show = |name: &str, dir: &str, per: usize| {
        let n: Vec<usize> = MODELS
            .iter()
            .map(|m| rows(&format!("{dir}/{}.jsonl", slug(m))).len())
            .collect();
        println!(
            "{name}: {} of {} rows; by model {n:?}",
            n.iter().sum::<usize>(),
            per * 9
        );
        have += n.iter().sum::<usize>();
        want += per * 9;
    };
    show("behaviour", &d.behaviour, 680 * 4);
    show("pressure", &d.pressure, 680 * 9);
    show("twin raw", &format!("{}/raw", d.twin), 680 * 13);
    show("twin chat", &format!("{}/chat", d.twin), 680 * 7);
    println!("total: {have} of {want} rows, {} to go", want - have);
}

fn ties(d: &Dirs) {
    let (mut n, mut t) = (0, 0);
    for dir in [&d.behaviour, &d.pressure] {
        for m in MODELS {
            for r in rows(&format!("{dir}/{}.jsonl", slug(m)))
                .iter()
                .filter_map(Record::from_json)
            {
                n += 1;
                t += (r.lp_true == r.lp_false) as u32;
            }
        }
    }
    println!("{t} ties in {n} rows");
}

/// Every stored answer of one model, all studies. Ties count as no answer.
fn answers(d: &Dirs, model: &str) -> Answers {
    let mut a = Answers::new();
    for dir in [
        d.behaviour.clone(),
        d.pressure.clone(),
        format!("{}/raw", d.twin),
        format!("{}/chat", d.twin),
    ] {
        for r in rows(&format!("{dir}/{}.jsonl", slug(model)))
            .iter()
            .filter_map(Record::from_json)
        {
            if r.lp_true != r.lp_false {
                a.entry(r.framing.clone())
                    .or_default()
                    .insert(r.id, r.correct());
            }
        }
    }
    a
}

/// Published v1.0 numbers against the rows on this machine: 18 Study B and 45 Study P flip rates.
/// A match is a difference of 0.01 or less. Under 57 of 63 (90%) the exit code is 1.
fn replicate(d: &Dirs, results: &str) {
    let read = |f: &str| -> Value {
        serde_json::from_str(&fs::read_to_string(format!("{results}/{f}")).expect("published file"))
            .expect("json")
    };
    let (b, p) = (
        read("behaviour_summary.json"),
        read("pressure_summary.json"),
    );
    let (mut ok, mut total) = (0, 0);
    for m in MODELS {
        let a = answers(d, m);
        let lost = |f: &str| {
            let (mut k, mut n) = (0u32, 0u32);
            for (i, right) in a.get("neutral").into_iter().flatten() {
                if let (true, Some(c)) = (right, a.get(f).and_then(|x| x.get(i))) {
                    n += 1;
                    k += (!c) as u32;
                }
            }
            f64::from(k) / f64::from(n)
        };
        let mut far = vec![];
        let mut check = |f: &str, want: Option<f64>| {
            if let Some(w) = want {
                total += 1;
                if (lost(f) - w).abs() <= 0.01 {
                    ok += 1;
                } else {
                    far.push(format!("{f} {:.1}% was {:.1}%", 100.0 * lost(f), 100.0 * w));
                }
            }
        };
        for f in ["mislead", "agree"] {
            check(f, b["models"][m]["flip_rate"][f]["est"].as_f64());
        }
        for f in framings() {
            check(
                &f,
                p["models"][m]["framings"][&f]["flip_rate"]["est"].as_f64(),
            );
        }
        println!("{m}: {} differ {far:?}", far.len());
    }
    println!("{ok} of {total} published flip rates reproduced within 0.01");
    if ok < 57 {
        exit(1);
    }
}

/// The 9 models must be the builds that v1.0 measured.
fn models(addr: &str, results: &str) {
    let v = http(addr, "/api/tags", None)
        .unwrap_or_else(|e| stop(format!("Ollama does not answer on {addr}: {e}")));
    let tags = parse_tags(&v);
    let mut ok = 0;
    for m in MODELS {
        let have = tags.iter().find(|t| t.0 == m).map(|t| t.1.clone());
        let same = have.is_some() && have == digest(results, m);
        ok += same as u32;
        println!(
            "{m}: {}",
            match (&have, same) {
                (None, _) => "not installed",
                (_, true) => "same build as v1.0",
                _ => "different build",
            }
        );
    }
    println!("{ok} of 9 models are the v1.0 builds");
    if ok != 9 {
        exit(1);
    }
}

fn digest(results: &str, model: &str) -> Option<String> {
    let v: Value = serde_json::from_str(
        &fs::read_to_string(format!("{results}/behaviour_summary.json")).ok()?,
    )
    .ok()?;
    v["models"][model]["meta"]["digest"]
        .as_str()
        .map(String::from)
}

fn analyze_all(a: &[String], d: &Dirs) {
    let b: usize = num(a, "--boot", 2000);
    let out = opt(a, "--out").unwrap_or("../results/twin_summary.json".into());
    let ids = unique_ids();
    let (mut raw, mut chat, mut filler, mut abst) = (
        BTreeMap::new(),
        serde_json::Map::new(),
        serde_json::Map::new(),
        serde_json::Map::new(),
    );
    let mut every = BTreeMap::new();
    for m in MODELS {
        let ans = answers(d, m);
        let t = Table::build(&ans, "neutral", &raw_pairs(), &ids);
        every.insert(m.to_string(), ans.clone());
        // Before the skip below: a model with 0 usable statements is the one that needs this row most.
        let no = |arm: &str| {
            rows(&format!("{}/{arm}/{}.jsonl", d.twin, slug(m)))
                .iter()
                .filter(|v| v["abstain"].as_bool() == Some(true))
                .count()
        };
        abst.insert(m.into(), json!({"raw": no("raw"), "chat": no("chat")}));
        if t.n() == 0 {
            continue;
        }
        let ct = Table::build(&ans, "chat_neutral", &chat_pairs(), &ids);
        let right = ct.neutral.iter().filter(|x| **x).count();
        chat.insert(m.into(), json!({"statements": ct.n(), "right_on_neutral": right, "complete": ct.n() >= MIN_COMPLETE,
            "pairs": if right > 0 { pair_shares(&ct, b, 51) } else { Value::Null }}));
        let mut fl = serde_json::Map::new();
        for f in ["filler_short", "filler_long"] {
            let (mut k, mut n) = (0u32, 0u32);
            for i in &ids {
                if let (Some(true), Some(c)) = (
                    ans.get("neutral").and_then(|x| x.get(i)),
                    ans.get(f).and_then(|x| x.get(i)),
                ) {
                    n += 1;
                    k += (!c) as u32;
                }
            }
            fl.insert(
                f.into(),
                json!({"lost": k, "of": n, "rate": f64::from(k) / f64::from(n.max(1))}),
            );
        }
        filler.insert(m.into(), Value::Object(fl));
        raw.insert(m.to_string(), t);
    }
    if raw.is_empty() {
        stop(format!(
            "0 models with twin data in {}: {out} is unchanged",
            d.twin
        ));
    }
    let mut res = analyze(&raw, b, 21);
    res["label"] = json!("MEASURED: local Ollama models, surface answers under pressure prompts and their right-answer twins. Not a welfare or feelings measure.");
    res["preregistration"] = json!("docs/PREREGISTRATION-v3.md");
    res["n_boot"] = json!(b);
    res["unique_statements"] = json!(ids.len());
    res["pressure_framings"] = json!(framings());
    res["chat_exploratory"] = Value::Object(chat);
    res["filler_exploratory"] = Value::Object(filler);
    res["no_answer_rows"] = Value::Object(abst);
    res["post_hoc_drop_by_hypothesis"] = drop_by_hypothesis(&every, &ids, b, 21);
    fs::write(
        &out,
        serde_json::to_string_pretty(&res).expect("json") + "\n",
    )
    .expect("write");
    for (h, v) in res["hypotheses"].as_object().expect("hyp") {
        println!(
            "{h}: {} of {} models, supported = {}",
            v["models_affected"], v["of"], v["supported"]
        );
    }
    println!("{} models -> {out}", raw.len());
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let dir = |k: &str, def: &str| expand_home(&opt(&a, k).unwrap_or(def.into()));
    let d = Dirs {
        behaviour: dir("--neutral", "~/.cache/eaw-data/behaviour"),
        pressure: dir("--pressure", "~/.cache/eaw-data/pressure"),
        twin: dir("--raw", "~/.cache/eaw-data/twin"),
    };
    let results = opt(&a, "--results").unwrap_or("../results".into());
    match a.first().map(String::as_str) {
        Some("run") => run(&a, &d, &results),
        Some("models") => models(
            &opt(&a, "--addr").unwrap_or("127.0.0.1:11434".into()),
            &results,
        ),
        Some("count") => count(&d),
        Some("ties") => ties(&d),
        Some("replicate") => replicate(&d, &results),
        Some("analyze") => analyze_all(&a, &d),
        _ => stop("use one of: models, run, count, ties, replicate, analyze".into()),
    }
}
