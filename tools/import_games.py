"""Copy the six Hornsoft Arcade games and their launcher from a Practice Dojo checkout into site/imbalance/games/.

    python3 tools/import_games.py /path/to/practice-dojo-site

The games are written for practicedojo.net, where they unlock from the home page and give rewards for
practice questions answered. The Imbalance has no questions, so each game runs in the standalone mode it
already has for opening from a file: no unlock gate, and rewards earned inside the game. "Back" goes to the
arcade at /games/ instead of the Practice Dojo home page. tools/site.py copies the folder to dist/games/.
Run this again whenever the games change on Practice Dojo.
"""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "imbalance", "games")
GAMES = ["star", "dash", "grove", "farm", "brawl", "city"]


def sub(text, old, new, count=None, regex=False, name=""):
    """Replace and insist that it matched, so a change on Practice Dojo can't silently break the port."""
    n = len(re.findall(old if regex else re.escape(old), text))
    if n == 0 or (count is not None and n != count):
        sys.exit(f"{name}: expected {count or 'some'} of {old!r}, found {n}; check the game's source")
    return re.sub(old if regex else re.escape(old), new.replace("\\", "\\\\") if not regex else new, text)


def game(src, gid):
    s = open(os.path.join(src, "site", gid + ".html"), encoding="utf-8").read()
    # standalone mode: every "opened from a file" check is true here
    s = sub(s, r"location\.protocol\s*===\s*(['\"])file:\1", "true", regex=True, name=gid)
    s = re.sub(r"location\.protocol\s*!==\s*(['\"])file:\1", "false", s)
    # links home go to the arcade (index.html, next to the game) instead of Practice Dojo's home page
    s = s.replace('<a href="/">Back to Practice Dojo</a>', '<a href="index.html">Back to the arcade</a>')
    s = s.replace("Save and go back to Practice Dojo", "Save and go back to the arcade")
    s = s.replace("Back to Practice Dojo", "Back to the arcade")
    s = s.replace(" · Practice Dojo</title>", " · The Imbalance</title>")
    if "file:" in s:
        sys.exit(f"{gid}: a file: check was left; check the game's source")
    return s


def launcher(src):
    s = open(os.path.join(src, "site", "games.html"), encoding="utf-8").read()
    s = sub(s, "<title>Hornsoft Arcade · Practice Dojo</title>",
            '<title>Hornsoft Arcade · The Imbalance</title>\n<link rel="canonical" href="https://theimbalance.net/games/">', 1, name="launcher")
    s = sub(s, '<meta name="robots" content="noindex,nofollow">\n', "", 1, name="launcher")
    s = sub(s, 'content="Pick a game from the Practice Dojo arcade."',
            'content="Six small games by Tyler Horn: a space shooter, a platformer, a creature town, a farm, a brawler and a city builder."', 1, name="launcher")
    s = sub(s, "a launcher for the six Practice Dojo games. Not linked from the site nav.",
            "a launcher for the six games, copied from Practice Dojo by tools/import_games.py.", 1, name="launcher")
    s = sub(s, '</svg>Practice Dojo</a>', '</svg>The Imbalance</a>', 1, name="launcher")
    s = sub(s, 'A = "/assets/launcher/"', 'A = "/games/assets/"', 1, name="launcher")
    s = sub(s, 'location.href = "/" + g.id + ".html"', 'location.href = "/games/" + g.id + ".html"', 1, name="launcher")
    return s


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(OUT, "assets"))
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(launcher(src))
    for gid in GAMES:
        open(os.path.join(OUT, gid + ".html"), "w", encoding="utf-8").write(game(src, gid))
        for kind in ("cover", "play"):
            shutil.copy(os.path.join(src, "site", "assets", "launcher", f"{gid}-{kind}-v1.webp"), os.path.join(OUT, "assets"))
    print("games copied to", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
