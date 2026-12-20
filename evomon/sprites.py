"""Karakter ASCII untuk beranda, tim, evolusi, dan battle."""
from functools import lru_cache

from rich.text import Text

WARNA = {"Water": "#67d4ff", "Fire": "#ff945c", "Grass": "#8ade94"}
BENTUK = {
    ("Water", False): r"""
       .
      / )
   .-'  '-.
  /        \
 (  o    o  )
<|    ww    |>
  \  ____  /
   \/    \/
""",
    ("Water", True): r"""
    /\  /\
 /\/  \/  \/\
 \  .----.  /
  >'      '<
<(  >    <  )>
  |   ww   |
 / \______/ \
 '-'      '-'
""",
    ("Fire", False): r"""
       (
    (   ) )
     ) ( (
   /\___/\
  ( o   o )  )
  /   ^   \ ((
 (___) (___)/'
""",
    ("Fire", True): r"""
    )  (  )
   ( /\ ) ((
 /\ /  \ /\ )
(  '----'  )
 \ >    < / ))
 /   vv   \((
/___/  \___\'
""",
    ("Grass", False): r"""
   ___   __
  (___\ /__)
       |
    .-----.
   ( o   o )
  /|   u   |\
   '-------'
    ()   ()
""",
    ("Grass", True): r"""
  _   .-.   _
 ( '>( * )<' )
  '-. '-' .-'
   / '---' \
  ( ^     ^ )
 <|    u    |>
   \_______/
   /_/   \_\
""",
}

_CERMIN = str.maketrans("/\\()<>", "\\/)(><")


@lru_cache(maxsize=None)
def sprite(elemen, evolusi=False, balik=False):
    baris = BENTUK[elemen, bool(evolusi)].strip("\n").splitlines()
    gambar = [teks.ljust(16) for teks in baris]
    gambar = [" " * 16] * (8 - len(gambar)) + gambar
    if balik:
        gambar = [teks[::-1].translate(_CERMIN) for teks in gambar]
    return Text("\n".join(gambar), style=f"bold {WARNA[elemen]}", no_wrap=True)
