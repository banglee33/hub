#!/usr/bin/env python3
"""뚜민 작품 허브 만들기

토픽이 달린 작품 레포마다 summary.md, 아이콘, 썸네일, 기획 그림을 읽어 와서
_site/ 폴더에 정적 웹페이지를 만들어요.

  python3 tools/build_hub.py
  python3 tools/build_hub.py --local banglee33/missilecraft=../missilecraft   # 내 컴퓨터 폴더로 미리 보기

작품 목록 = (hub.yml 의 owner 계정에서 topic 이 달린 공개 레포) + projects.yml 의 include - hide
"""
import argparse
import datetime as dt
import io
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import markdown
import qrcode
import qrcode.image.svg
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
UA = {"User-Agent": "ttumin-hub-builder"}


# ---------- 가져오기 ----------
class Source:
    """레포 하나에서 파일을 읽어요. 인터넷(raw.githubusercontent.com) 또는 내 폴더."""

    def __init__(self, full, branch, local=None):
        self.full = full
        self.owner, self.repo = full.split("/", 1)
        self.local = Path(local) if local else None
        self.base = f"https://raw.githubusercontent.com/{full}/{branch}/"

    def get(self, path, required=True):
        path = path.lstrip("./")
        if self.local:
            p = self.local / path
            if p.is_file():
                return p.read_bytes()
            if required:
                raise FileNotFoundError(f"{self.full}: {path} 파일이 없어요")
            return None
        url = self.base + urllib.request.quote(path)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    if required:
                        raise FileNotFoundError(f"{self.full}: {path} 파일이 없어요 (404)")
                    return None
                err = e
            except Exception as e:  # 잠깐 끊긴 경우 다시 시도
                err = e
            time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"{self.full}: {path} 를 받지 못했어요 ({err})")


# ---------- 작품 레포 찾기 ----------
def api(path):
    headers = {**UA, "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def discover(owner, topic):
    """owner 계정의 공개 레포 중에서 topic 이 달린 레포를 찾아요. (템플릿·포크는 빼요)"""
    found, page = [], 1
    while True:
        repos = api(f"/users/{owner}/repos?type=owner&per_page=100&page={page}")
        for r in repos:
            if topic in (r.get("topics") or []) and not r.get("private") and not r.get("fork") and not r.get("is_template"):
                found.append(r["full_name"])
        if len(repos) < 100:
            return found
        page += 1


def repo_list(cfg, local):
    raw = yaml.safe_load((ROOT / "projects.yml").read_text(encoding="utf-8")) or {}
    if isinstance(raw, list):  # 예전 형식: 레포 목록만 적은 경우
        raw = {"include": raw}
    include = list(raw.get("include") or [])
    hide = {h.lower() for h in (raw.get("hide") or [])}
    found = []
    if cfg.get("topic"):
        try:
            found = discover(cfg["owner"], cfg["topic"])
            print(f"토픽 '{cfg['topic']}' 레포 {len(found)}개: {', '.join(found) or '없음'}")
        except Exception as e:
            if not local:
                # 목록을 못 받았는데 계속하면 작품이 사라진 사이트가 올라가요. 멈춰서 지금 사이트를 지켜요.
                sys.exit(f"깃헙에서 레포 목록을 받지 못했어요: {e}")
            print(f"  ! 레포 목록을 받지 못해서 --local 로 준 레포만 써요: {e}", file=sys.stderr)
    seen, out = set(), []
    for full in found + include + list(local):
        k = full.lower()
        if k not in seen and k not in hide:
            seen.add(k)
            out.append(full)
    return out


# ---------- summary.md 읽기 ----------
def parse_summary(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(2)


def as_list(v):
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [s.strip() for s in re.split(r"[,·]", str(v)) if s.strip()]


def as_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if v:
        try:
            return dt.date.fromisoformat(str(v)[:10])
        except ValueError:
            pass
    return None


def ko_date(d):
    return f"{d.year}년 {d.month}월 {d.day}일" if d else ""


def body_html(body):
    # 맨 위 제목(# 게임이름)은 페이지 제목과 겹치니까 빼요
    body = re.sub(r"^\s*#\s+[^\n]*\n", "", body, count=1)
    return markdown.markdown(body, extensions=["tables", "sane_lists"])


# ---------- 그림 ----------
def open_img(data):
    im = Image.open(io.BytesIO(data))
    im = ImageOps.exif_transpose(im)  # 폰 사진 회전 바로잡기
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
    return im


def save(im, path, size=None, fmt="WEBP", quality=82):
    im = im.copy()
    if size:
        im.thumbnail(size, Image.LANCZOS)
    if fmt == "JPEG" and im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        im = bg
    path.parent.mkdir(parents=True, exist_ok=True)
    # exif 를 넣지 않고 저장해서 위치 같은 사진 정보가 남지 않아요
    im.save(path, fmt, quality=quality, method=6) if fmt == "WEBP" else im.save(path, fmt, quality=quality, optimize=True)
    return im.size


def qr_svg(url):
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, border=2, box_size=10)
    svg = img.to_string(encoding="unicode")
    svg = re.sub(r"^<\?xml[^>]*>\s*", "", svg)
    return svg.replace("<svg ", '<svg role="img" aria-label="작품 주소 QR코드" ', 1)


# ---------- 프로젝트 하나 ----------
def load_project(src):
    meta, body = parse_summary(src.get("summary.md").decode("utf-8"))
    slug = re.sub(r"[^a-z0-9-]", "-", src.repo.lower())
    url = meta.get("url")
    if not url:
        cname = src.get("CNAME", required=False)
        if cname and cname.decode().strip():
            url = f"https://{cname.decode().strip()}/"
        else:
            url = f"https://{src.owner}.github.io/{src.repo}/"
    url = str(url)
    repo_url = str(meta.get("repo") or f"https://github.com/{src.full}")

    def link(v):
        if not v:
            return None
        v = str(v)
        return v if re.match(r"^https?://", v) else url.rstrip("/") + "/" + v.lstrip("./")

    adir = OUT / "assets" / slug
    p = {
        "slug": slug,
        "repo": src.full,
        "title": str(meta.get("title") or src.repo),
        "description": str(meta.get("description") or ""),
        "author": str(meta.get("author") or ""),
        "version": str(meta.get("version") or ""),
        "type": str(meta.get("type") or "게임"),
        "status": str(meta.get("status") or ""),
        "genre": str(meta.get("genre") or ""),
        "platforms": as_list(meta.get("platforms")),
        "orientation": str(meta.get("orientation") or ""),
        "tags": as_list(meta.get("tags")),
        "created": as_date(meta.get("created")),
        "updated": as_date(meta.get("updated")),
        "url": url,
        "repo_url": repo_url,
        # 기획서 파일이 레포에 실제로 있을 때만 링크를 보여줘요
        "plan_url": link(meta.get("plan")) if meta.get("plan") and src.get(str(meta["plan"]), required=False) else None,
        "body": body_html(body),
        "qr": qr_svg(url),
        "sketches": [],
    }

    icon = src.get(str(meta.get("icon") or "icon-512.png"), required=False)
    if icon:
        im = open_img(icon)
        save(im, adir / "icon.webp", (192, 192))
        save(im, adir / "icon.png", (192, 192), fmt="PNG")
        p["icon"] = f"assets/{slug}/icon.webp"

    thumb = src.get(str(meta.get("thumbnail") or "thumbnail.png"), required=False)
    if thumb:
        im = open_img(thumb)
        save(im, adir / "thumb.webp", (1200, 1200))
        save(im, adir / "thumb-s.webp", (720, 720))
        save(ImageOps.fit(im, (1200, 630), Image.LANCZOS), adir / "og.jpg", fmt="JPEG", quality=84)
        p["thumb"] = f"assets/{slug}/thumb.webp"
        p["thumb_s"] = f"assets/{slug}/thumb-s.webp"
        p["og"] = f"assets/{slug}/og.jpg"

    for i, path in enumerate(as_list(meta.get("sketches")), 1):
        data = src.get(path, required=False)
        if not data:
            print(f"  ! 기획 그림을 찾지 못했어요: {path}", file=sys.stderr)
            continue
        im = open_img(data)
        w, h = save(im, adir / f"sketch-{i}.webp", (1800, 1800), quality=80)
        tw, th = save(im, adir / f"sketch-{i}-s.webp", (720, 720), quality=78)
        p["sketches"].append({"src": f"assets/{slug}/sketch-{i}.webp", "small": f"assets/{slug}/sketch-{i}-s.webp", "w": tw, "h": th})
    return p


# ---------- 전체 ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="append", default=[], help="아이디/레포=폴더 (인터넷 대신 내 폴더에서 읽기)")
    args = ap.parse_args()
    local = dict(x.split("=", 1) for x in args.local)

    cfg = yaml.safe_load((ROOT / "hub.yml").read_text(encoding="utf-8"))
    repos = repo_list(cfg, local)
    site_url = f"https://{cfg['domain'].strip('/')}/"

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "static", OUT, dirs_exist_ok=True)

    projects, failed = [], []
    for full in repos:
        print(f"- {full}")
        try:
            projects.append(load_project(Source(full, cfg.get("branch", "main"), local.get(full))))
        except Exception as e:
            print(f"  ! 건너뛰어요: {e}", file=sys.stderr)
            failed.append(full)
    if repos and not projects:
        sys.exit("작품을 하나도 읽지 못했어요. 지금 사이트를 지우지 않으려고 멈춰요.")

    # 처음 만든 순서로 번호를 붙이고, 새 작품이 위로 오게 보여줘요
    far = dt.date(9999, 1, 1)
    for n, p in enumerate(sorted(projects, key=lambda p: (p["created"] or p["updated"] or far, p["repo"].lower())), 1):
        p["no"] = n
    projects.sort(key=lambda p: p["no"], reverse=True)
    types = sorted({p["type"] for p in projects})

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]))
    env.filters["ko_date"] = ko_date
    common = {"cfg": cfg, "site_url": site_url, "year": dt.date.today().year}

    def write(rel, tpl, **kw):
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        depth = rel.count("/")
        path.write_text(env.get_template(tpl).render(root="../" * depth, page_path=rel.removesuffix("index.html"), **common, **kw), encoding="utf-8")

    write("index.html", "index.html", projects=projects, types=types)
    for p in projects:
        write(f"p/{p['slug']}/index.html", "project.html", p=p)
    write("404.html", "404.html")

    # 다른 곳에서도 쓸 수 있게 작품 목록을 JSON으로도 남겨요
    pub = [{k: (v.isoformat() if isinstance(v, dt.date) else v) for k, v in p.items() if k not in ("body", "qr")} for p in projects]
    (OUT / "projects.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"완성: 작품 {len(projects)}개 → {OUT}")
    if failed:
        print(f"읽지 못한 레포: {', '.join(failed)}", file=sys.stderr)


if __name__ == "__main__":
    main()
