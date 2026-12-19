"""Copy eight Hornsoft games and their cover art from a Practice Dojo checkout into site/imbalance/games/.

    python3 tools/import_games.py /path/to/practice-dojo-site

The games are written for practicedojo.net, where they unlock from the home page and give rewards for
practice questions answered. The Imbalance has no questions, so each game runs in the standalone mode it
already has for opening from a file: no unlock gate, and rewards earned inside the game. "Back" goes to the
games page at /games/ instead of the Practice Dojo home page. tools/site.py copies the folder to dist/games/
and writes the /games/ page itself in the site's own style.
Run this again whenever these games change on Practice Dojo. The strategy launcher is managed separately.
"""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "imbalance", "games")
GAMES = ["star", "dash", "grove", "farm", "brawl", "city", "bell", "cistern"]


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
    return s.replace("PRACTICE DOJO", "ARCADE").replace("index.html", "/games/").replace("//games/","/games/").replace("favicon.svg", "/favicon.svg")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = sys.argv[1]
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    for gid in GAMES:
        open(os.path.join(OUT, gid + ".html"), "w", encoding="utf-8").write(game(src, gid))
        shutil.copy(os.path.join(src, "site", "assets", "launcher", f"{gid}-cover-v1.webp"), os.path.join(OUT, "assets"))
    print("games copied to", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
