"""Profil panelini günceller: açık repoları sayar, 42 projelerindeki C satırlarını hesaplar.

Yalnızca standart kütüphane ve git kullanır. Her gün .github/workflows/panel.yml çalıştırır.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

USER = "catgiller"
ROOT = Path(__file__).resolve().parent.parent

# Repo adı -> grafikte görünecek ad. Yeni bir 42 projesi açınca buraya ekle.
PROJECTS = {
    "libft": "libft",
    "ft_printf": "ft_printf",
    "get_next_line": "get_next_line",
    "minitalk": "minitalk",
    "push_swap": "push_swap",
    "philosophers": "philosophers",
    "so_long": "so_long",
    "netpractice": "netpractice",
    "minishell": "minishell",
    "cub3d": "cub3D",
}
# Başka projelere kopyalanan hazır kütüphaneler sayılmaz.
VENDORED = {"libft", "ft_printf", "gnl", "get_next_line", "mlx"}
MAX_BARS = 9


def public_repos():
    names, page = [], 1
    while True:
        url = f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}"
        headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
            batch = json.load(r)
        names += [repo["name"] for repo in batch if not repo["private"]]
        if len(batch) < 100:
            return names
        page += 1


def count_c_lines(folder):
    total = 0
    for path in folder.rglob("*.[ch]"):
        parts = [p.lower() for p in path.relative_to(folder).parts[:-1]]
        if any(p in VENDORED or "minilibx" in p for p in parts):
            continue
        text = path.read_text(errors="ignore")
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        text = re.sub(r"//[^\n]*", "", text)
        total += sum(1 for line in text.splitlines() if line.strip())
    return total


def number(n):
    return f"{n:,}".replace(",", ".")


def bars(counts):
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:MAX_BARS]
    biggest = top[0][1]
    out = []
    for i, (name, lines) in enumerate(top):
        y, width = 255 + i * 28, max(2, round(lines / biggest * 215))
        out.append(
            f'<text x="450" y="{y + 16}" class="m" font-size="18" fill="#f4f1e8">{name}</text>'
            f'<rect class="br" x="586" y="{y + 1}" width="{width}" height="19" fill="#f2c230" '
            f'style="transform-origin:586px 0;animation-delay:{0.3 + i * 0.07:.2f}s"/>'
            f'<text x="{596 + width}" y="{y + 17}" class="m" font-size="18" fill="#aaa69a">{number(lines)}</text>'
        )
    return "".join(out)


def main():
    repos = public_repos()
    projects = [name for name in PROJECTS if name in repos]
    if not projects:
        raise SystemExit("42 projesi bulunamadı, panel değiştirilmedi.")
    counts = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in projects:
            target = Path(tmp) / name
            subprocess.run(
                ["git", "clone", "-q", "--depth", "1", f"https://github.com/{USER}/{name}", str(target)],
                check=True,
            )
            lines = count_c_lines(target)
            if lines:
                counts[PROJECTS[name]] = lines

    svg = (ROOT / "panel" / "template.svg").read_text(encoding="utf-8")
    for key, value in {
        "@@REPOS@@": str(len(repos)),
        "@@PROJECTS@@": str(len(projects)),
        "@@LINES@@": number(sum(counts.values())),
        "@@BARS@@": bars(counts),
    }.items():
        svg = svg.replace(key, value)
    (ROOT / "dashboard.svg").write_text(svg, encoding="utf-8")

    # Görsel değişince README'deki sürümü de değiştir ki GitHub eski kopyayı göstermesin.
    version = hashlib.sha256(svg.encode()).hexdigest()[:8]
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    readme.write_text(re.sub(r"dashboard\.svg\?v=\w+", f"dashboard.svg?v={version}", text), encoding="utf-8")
    print(f"{len(repos)} repo, {len(projects)} proje, {sum(counts.values())} satır: {counts}")


if __name__ == "__main__":
    main()
