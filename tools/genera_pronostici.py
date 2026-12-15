"""Scarica le partite e genera tutti i ranking: per default quelli di oggi."""
from .operazioni_giornaliere import predictions, target_date


def main():
    predictions(target_date("pronostici"))


if __name__ == "__main__":
    main()
