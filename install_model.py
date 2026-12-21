from src.embeddings import download

if __name__ == "__main__":
    download()
    from src.uskudar import INDEX

    INDEX.prepare()
    if not INDEX.encoder:
        raise SystemExit("Model initialization failed: " + INDEX.problem)
    print("CPU model ready", INDEX.status, flush=True)
