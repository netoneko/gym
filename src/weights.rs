use anyhow::{bail, ensure, Context, Result};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs, io::Write, path::Path};
use tempfile::NamedTempFile;

fn hash(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}

struct Reader<'a>(&'a [u8]);
impl<'a> Reader<'a> {
    fn take(&mut self, n: usize) -> Result<&'a [u8]> {
        let (a, b) = self.0.split_at_checked(n).context("truncated GGUF")?;
        self.0 = b;
        Ok(a)
    }
    fn u32(&mut self) -> Result<u32> {
        Ok(u32::from_le_bytes(self.take(4)?.try_into()?))
    }
    fn size(&mut self) -> Result<usize> {
        Ok(u64::from_le_bytes(self.take(8)?.try_into()?).try_into()?)
    }
    fn text(&mut self) -> Result<&'a str> {
        let n = self.size()?;
        Ok(std::str::from_utf8(self.take(n)?)?)
    }
    fn skip(&mut self, k: u32, depth: u8) -> Result<()> {
        ensure!(depth < 8, "nested metadata");
        let n = match k {
            0 | 1 | 7 => 1,
            2 | 3 => 2,
            4..=6 => 4,
            10..=12 => 8,
            8 => self.size()?,
            9 => {
                let ty = self.u32()?;
                for _ in 0..self.size()? {
                    self.skip(ty, depth + 1)?;
                }
                return Ok(());
            }
            _ => bail!("metadata type {k}"),
        };
        self.take(n)?;
        Ok(())
    }
}
#[derive(Debug)]
struct Tensor {
    shape: Vec<usize>,
    ty: u32,
    start: usize,
    len: usize,
}
fn index(data: &[u8]) -> Result<BTreeMap<String, Tensor>> {
    let mut r = Reader(data);
    ensure!(r.take(4)? == b"GGUF" && r.u32()? == 3, "expected GGUF v3");
    let n = r.size()?;
    let mut align = 32;
    for _ in 0..r.size()? {
        let key = r.text()?;
        let ty = r.u32()?;
        if key == "general.alignment" {
            ensure!(ty == 4, "alignment type");
            align = r.u32()? as usize;
        } else {
            r.skip(ty, 0)?;
        }
    }
    ensure!(align.is_power_of_two(), "alignment");
    let mut items = Vec::new();
    for _ in 0..n {
        let name = r.text()?.to_owned();
        let rank = r.u32()?;
        ensure!((1..=4).contains(&rank), "rank");
        let mut shape = Vec::new();
        let mut count = 1usize;
        for _ in 0..rank {
            let d = r.size()?;
            ensure!(d > 0, "zero dimension");
            count = count.checked_mul(d).context("dimension overflow")?;
            shape.push(d);
        }
        shape.reverse();
        let ty = r.u32()?;
        let offset = r.size()?;
        ensure!(offset % align == 0, "unaligned tensor");
        let len = if ty == 0 {
            count.checked_mul(4).context("tensor overflow")?
        } else {
            0
        };
        items.push((offset, name, shape, ty, len));
    }
    let base = (data.len() - r.0.len())
        .checked_next_multiple_of(align)
        .context("alignment overflow")?;
    items.sort_by_key(|i| i.0);
    let mut end = data.len();
    let mut map = BTreeMap::new();
    for (off, name, shape, ty, len) in items.into_iter().rev() {
        let start = base.checked_add(off).context("offset overflow")?;
        ensure!(
            start < end && len <= end - start,
            "overlap or invalid bounds {name}"
        );
        ensure!(
            map.insert(
                name,
                Tensor {
                    shape,
                    ty,
                    start,
                    len
                }
            )
            .is_none(),
            "duplicate tensor"
        );
        end = start;
    }
    Ok(map)
}
pub fn inspect(path: &str) -> Result<()> {
    for (name, t) in index(&fs::read(path)?)? {
        println!(
            "{}",
            json!({"name":name,"shape":t.shape,"type_id":t.ty,"offset":t.start})
        );
    }
    Ok(())
}
fn input(root: &Path, path: &str, digest: &str) -> Result<Vec<u8>> {
    ensure!(
        Path::new(path).components().all(|c| matches!(
            c,
            std::path::Component::Normal(_) | std::path::Component::CurDir
        )),
        "relative files only"
    );
    let p = root.join(path).canonicalize()?;
    ensure!(p.starts_with(root) && p.is_file(), "invalid input path");
    let bytes = fs::read(p)?;
    ensure!(
        digest == format!("sha256:{}", hash(&bytes)),
        "hash mismatch {path}"
    );
    Ok(bytes)
}
fn ranges(shape: &[usize], selection: &str) -> Result<Vec<std::ops::Range<usize>>> {
    if selection == "ALL" {
        return Ok(shape.iter().map(|&n| 0..n).collect());
    }
    let parts = selection.split(',').collect::<Vec<_>>();
    ensure!(parts.len() == shape.len(), "selection rank");
    parts
        .iter()
        .zip(shape)
        .map(|(s, &n)| {
            ensure!(
                s.bytes().all(|c| c.is_ascii_digit() || c == b':'),
                "invalid selector"
            );
            let (a, b) = if let Some((a, b)) = s.split_once(':') {
                (a.parse()?, b.parse()?)
            } else {
                let i = s.parse::<usize>()?;
                (i, i.checked_add(1).context("overflow")?)
            };
            ensure!(a < b && b <= n, "selection bounds");
            Ok(a..b)
        })
        .collect()
}
fn float(b: &[u8]) -> f32 {
    f32::from_le_bytes(b[..4].try_into().unwrap())
}
fn edit(root: &Path, t: &Tensor, words: &[&str], bytes: &mut [u8]) -> Result<(usize, usize)> {
    ensure!(t.ty == 0, "only F32 is editable");
    let mut vectors = None;
    let scale = match words {
        ["SCALE" | "ADD", _, "F32", _, "BY", number] => number,
        ["RANK1", _, "F32", "ALL", "LEFT", l, lh, "RIGHT", r, rh, "BY", number] => {
            let left = input(root, l, lh)?;
            let right = input(root, r, rh)?;
            ensure!(
                t.shape.len() == 2 && left.len() == t.shape[0] * 4 && right.len() == t.shape[1] * 4,
                "vector dimensions"
            );
            vectors = Some((left, right));
            number
        }
        _ => bail!("invalid instruction"),
    }
    .parse::<f32>()?;
    ensure!(scale.is_finite(), "nonfinite scale");
    let ranges = ranges(&t.shape, words[3])?;
    let mut changed = 0;
    let mut selected = 0;
    for (i, b) in bytes.as_chunks_mut::<4>().0.iter_mut().enumerate() {
        let mut pos = i;
        if !ranges.iter().zip(&t.shape).rev().all(|(r, n)| {
            let x = pos % n;
            pos /= n;
            r.contains(&x)
        }) {
            continue;
        }
        let v = float(b);
        let next = match &vectors {
            Some((l, r)) => {
                let n = t.shape[1];
                v + scale * (float(&l[i / n * 4..]) * float(&r[i % n * 4..]))
            }
            None if words[0] == "ADD" => v + scale,
            None => v * scale,
        };
        ensure!(next.is_finite(), "nonfinite value");
        selected += 1;
        changed += usize::from(v.to_bits() != next.to_bits());
        b.copy_from_slice(&next.to_le_bytes());
    }
    Ok((selected, changed))
}
pub fn run(file: &str, out: Option<&str>) -> Result<()> {
    let path = Path::new(file).canonicalize()?;
    let root = path.parent().context("recipe directory")?;
    let recipe = fs::read_to_string(&path)?;
    let mut lines = recipe
        .lines()
        .map(str::trim)
        .filter(|s| !s.is_empty() && !s.starts_with('#'))
        .map(|s| s.split_ascii_whitespace().collect::<Vec<_>>());
    ensure!(
        lines.next() == Some(vec!["VERSION", "1"]),
        "expected VERSION 1"
    );
    let from = lines.next().context("missing FROM")?;
    let ["FROM", src, digest] = from.as_slice() else {
        bail!("expected FROM")
    };
    let mut data = input(root, src, digest)?;
    let map = index(&data)?;
    let mut steps = Vec::new();
    let mut seen = Vec::new();
    for words in lines {
        let name = *words.get(1).context("missing tensor")?;
        let t = map.get(name).context(format!("unknown tensor {name}"))?;
        let b = &mut data[t.start..t.start + t.len];
        let before = hash(b);
        let (selected, changed) = edit(root, t, &words, b).with_context(|| words.join(" "))?;
        let selection = ranges(&t.shape, words[3])?;
        let overlap = seen
            .iter()
            .any(|(key, prev): &(&str, Vec<std::ops::Range<usize>>)| {
                *key == name
                    && prev
                        .iter()
                        .zip(&selection)
                        .all(|(x, y)| x.start < y.end && y.start < x.end)
            });
        seen.push((name, selection));
        steps.push(json!({"instruction":words,"shape":t.shape,"selected":selected,"changed":changed,"overlap":overlap,"before":before,"after":hash(b)}));
    }
    ensure!(!steps.is_empty(), "missing edit");
    let expected = hash(&data);
    let manifest = json!({"schema":1,"builder":env!("CARGO_PKG_VERSION"),"lock_sha256":hash(include_bytes!("../Cargo.lock")),"recipe_sha256":hash(recipe.as_bytes()),"source":from,"steps":steps,"bytes":data.len(),"output_sha256":expected});
    if let Some(out) = out {
        let dir = Path::new(out)
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        let mut staged = NamedTempFile::new_in(dir)?;
        staged.write_all(&data)?;
        staged.as_file().sync_all()?;
        drop(data);
        ensure!(
            hash(&fs::read(staged.path())?) == expected,
            "output verification failed"
        );
        let mut meta = NamedTempFile::new_in(dir)?;
        writeln!(meta, "{manifest}")?;
        meta.as_file().sync_all()?;
        let side = format!("{out}.json");
        meta.persist_noclobber(&side)?;
        if let Err(e) = staged.persist_noclobber(out) {
            fs::remove_file(side)?;
            return Err(e.into());
        }
    }
    println!("{manifest}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn matrix() -> Tensor {
        Tensor {
            shape: vec![2, 3],
            ty: 0,
            start: 0,
            len: 24,
        }
    }
    fn bytes(v: &[f32]) -> Vec<u8> {
        v.iter().flat_map(|x| x.to_le_bytes()).collect()
    }
    #[test]
    fn ordered_slices() -> Result<()> {
        let mut data = bytes(&[1.; 6]);
        for line in ["ADD t F32 0:2,1 BY 2", "SCALE t F32 1,1:3 BY 4"] {
            edit(
                Path::new("."),
                &matrix(),
                &line.split_whitespace().collect::<Vec<_>>(),
                &mut data,
            )?;
        }
        assert_eq!(data, bytes(&[1., 3., 1., 1., 12., 4.]));
        Ok(())
    }
    #[test]
    fn rank_one() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let root = dir.path().canonicalize()?;
        let l = bytes(&[1., 2.]);
        let r = bytes(&[2., 4., 6.]);
        fs::write(root.join("l"), &l)?;
        fs::write(root.join("r"), &r)?;
        let line = format!(
            "RANK1 t F32 ALL LEFT l sha256:{} RIGHT r sha256:{} BY 0.5",
            hash(&l),
            hash(&r)
        );
        let mut data = vec![0; 24];
        edit(
            &root,
            &matrix(),
            &line.split_whitespace().collect::<Vec<_>>(),
            &mut data,
        )?;
        assert_eq!(data, bytes(&[1., 2., 3., 2., 4., 6.]));
        Ok(())
    }
    #[test]
    fn bad_inputs() {
        for s in ["1", "1,3", "2,0", "0,2:1", "0,-1"] {
            assert!(ranges(&[2, 3], s).is_err())
        }
        let mut t = matrix();
        t.ty = 12;
        assert!(edit(
            Path::new("."),
            &t,
            &["ADD", "t", "F32", "ALL", "BY", "1"],
            &mut []
        )
        .is_err());
        assert!(index(b"GGUF").is_err());
    }
    #[test]
    fn build_and_no_clobber() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let p = dir.path();
        let mut model = b"GGUF".to_vec();
        model.extend(3u32.to_le_bytes());
        for n in [1u64, 0, 1] {
            model.extend(n.to_le_bytes());
        }
        model.push(b't');
        model.extend(1u32.to_le_bytes());
        model.extend(2u64.to_le_bytes());
        model.extend(0u32.to_le_bytes());
        model.extend(0u64.to_le_bytes());
        model.resize(64, 0);
        model.extend(bytes(&[1., 2.]));
        fs::write(p.join("m"), &model)?;
        let file = p.join("Weightsfile");
        let out = p.join("out");
        fs::write(
            &file,
            format!(
                "VERSION 1\nFROM m sha256:{}\nSCALE t F32 1 BY 2",
                hash(&model)
            ),
        )?;
        let args = (file.to_str().unwrap(), Some(out.to_str().unwrap()));
        run(args.0, None)?;
        assert!(!out.exists());
        run(args.0, args.1)?;
        assert!(run(args.0, args.1).is_err());
        model[68..].copy_from_slice(&4f32.to_le_bytes());
        assert_eq!(fs::read(out)?, model);
        Ok(())
    }
}
