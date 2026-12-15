"""Scarica e registra i risultati: per default quelli di ieri."""
from .operazioni_giornaliere import results, target_date


def main():
    results(target_date("risultati"))


if __name__ == "__main__":
    main()
