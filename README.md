# static-site-doctor

A pre-deploy gate for hand-maintained static sites. One zero-dependency
Python script that checks your site directory before you deploy, so a
broken page never overwrites a working one.

Born from running [gewu365.com](https://www.gewu365.com), a static site
where every article is a subdirectory and the homepage is a directory
listing. Every check here exists because its failure once shipped.

## What it checks

- Homepage exists, is non-trivial, has a viewport meta, and fits a size budget
- Every subdirectory has an `index.html` with a title and viewport meta
- The homepage directory actually links to every subdirectory
- Every page ships a share cover image, and its `og:image` points at its own cover
- No placeholders or local path leaks (`TODO`, `file://`, ...) reach production
- Optional: a manifest file whose entries match the subdirectories 1:1

## Usage

```bash
python3 site_doctor.py path/to/site
```

Exit code 0 means safe to deploy. Any failure exits 1 and names the page
and the rule it broke:

```
FAIL /guide/cover.png exists and is non-trivial
1 failure(s)
```

## Configuration

Drop a `site-doctor.json` in the site root (see `examples/demo-site/`):

```json
{
  "base_url": "https://example.com",
  "cover_name": "cover.png",
  "home_max_bytes": 30000,
  "manifest": "manifest.json",
  "forbidden": ["TODO", "Lorem ipsum", "file://"]
}
```

All fields are optional. Python 3.9+, standard library only.

## License

MIT
