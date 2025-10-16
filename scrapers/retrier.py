import time
from typing import Callable, Tuple, Type
from .scrap_licitacao import WebScraper

class ScraperRetrier:
    """
    Executa WebScraper.read_all() com até N tentativas em caso de erro,
    aguardando `delay` segundos entre elas.
    """
    def __init__(
        self,
        tries: int = 10,
        delay: int = 10,
        exceptions: Tuple[Type[BaseException], ...] = (Exception,),
    ):
        self.scraper = WebScraper()
        self.tries = tries
        self.delay = delay
        self.exceptions = exceptions

    def run(self, *args, **kwargs):
        """
        Chama scraper.read_all(*args, **kwargs). Se der uma das exceções
        especificadas, espera `delay` s e tenta de novo, até `tries` vezes.
        """
        last_exc = None
        for attempt in range(1, self.tries + 1):
            try:
                return self.scraper.read_all(*args, **kwargs)
            except self.exceptions as e:
                last_exc = e
                if attempt < self.tries:
                    print(f"[ScraperRetrier] tentativa {attempt} falhou: {e!r}. "
                          f"Repetindo em {self.delay}s…")
                    time.sleep(self.delay)
                else:
                    print(f"[ScraperRetrier] tentativa {attempt} falhou: {e!r}. "
                          "Sem mais tentativas.")
        # se chegar aqui, todas as tentativas falharam
        raise last_exc

# — Exemplo de uso —
if __name__ == "__main__":
    runner = ScraperRetrier(tries=3, delay=10, exceptions=(Exception,))
    try:
        runner.run()
        print("scraper.read_all() executou com sucesso.")
    except Exception as e:
        print("Todas as tentativas falharam:", e)
