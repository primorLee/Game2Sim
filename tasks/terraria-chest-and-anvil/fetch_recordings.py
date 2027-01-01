"""Download the fixed trial archive without credentials, checking each digest."""

from concurrent.futures import ThreadPoolExecutor

from fetch_assets import ROOT, ensure

BASE = "https://raw.githubusercontent.com/ZSHYC/Game2Sim/f48f388a8b1e6a3b1c35511b5517d4ea869253fa/recordings/terraria-chest-and-anvil/"


def main():
    lines = (ROOT / "results" / "recordings.sha256").read_text().splitlines()
    entries = []
    for line in lines:
        digest, name = line.split()
        if "/" in name or not name.endswith(".json.gz"):
            raise ValueError(name)
        entries.append(("trials/" + name, BASE + name, digest))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(ensure, entries))
    print(f"Verified {len(entries)} recordings under downloads/trials/")
    print("Run python audit.py downloads/trials to check the events and frames.")


if __name__ == "__main__":
    main()
