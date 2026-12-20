from rich.console import Console
from rich.panel import Panel

from .database import Database
from .exceptions import EvomonError
from .repository import Repository
from .service import EvomonService
from .tampilan import Tampilan


def main():
    try:
        db = Database()
    except EvomonError as e:
        Console().print(Panel(str(e), title="Progres belum bisa dibuka", border_style="red"))
        raise SystemExit(1) from None
    try:
        Tampilan(EvomonService(Repository(db.conn))).jalankan()
    finally:
        db.tutup()


if __name__ == "__main__":
    main()
