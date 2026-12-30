# CRC

CRC (formerly CRC Mapper; Saint-André et al. 2016, *Genome Research*) maps core
regulatory circuitries. It takes super-enhancer-associated transcription factors,
scans their enhancers for TF motifs with FIMO, and scores the auto-regulated TF
cliques. This container wraps [linlabcode/CRC](https://github.com/linlabcode/CRC)
(2.0.0a1, pinned commit) with MEME Suite 5.5.9 (`fimo`, `fasta-get-markov`).

## Quick Start

```bash
docker pull ghcr.io/khan-lab/crc:latest
```

## Usage

```bash
docker run --rm \
    -v /path/to/data:/data \
    -v /path/to/chroms:/genome/chroms \
    -v /path/to/output:/out \
    ghcr.io/khan-lab/crc:latest \
    crc -e /data/SE_REGION_TO_GENE_symbols.txt \
        -g HG38 \
        -c /genome/chroms \
        -s /data/peaks.bed \
        -o /out/crc \
        -n sample1
```

## Inputs

| Option | Input |
|--------|-------|
| `-e` | ROSE2 super-enhancer `REGION_TO_GENE` table, with gene **symbols** in `OVERLAP_GENES`, `PROXIMAL_GENES` and `CLOSEST_GENE` |
| `-g` | Genome build: `HG19`, `HG38`, `MM10` or `RN6` |
| `-c` | Folder with one FASTA per chromosome (`<chrom>.fa`), **50 bases per line** (crc reads sequence by byte offset) |
| `-s` | Peak BED file; motifs are searched in the peaks inside each super-enhancer |

## Mount Points

| Host Path | Container Path | Purpose |
|-----------|---------------|---------|
| Enhancer table / peaks | `/data` | Inputs |
| Per-chromosome FASTA folder | `/genome/chroms` | Reference sequence |
| Output directory | `/out` | CRC results |

## Image Tags

| Tag | Description |
|-----|-------------|
| `latest` | Most recent release |
| `X.Y.Z` | Pinned release version |
| `edge` | Latest `main` branch build |
| `sha-<short>` | Specific commit build |

## Notes

- CRC's `setup.py` pins `networkx<=2.3`, which runs on Python 3.8 with `decorator` 4.x,
  and networkx 2.3 needs numpy < 1.24 (it uses `np.int`), so the image uses
  Python 3.8 with numpy 1.23.5 and runs the upstream code unpatched.
- CRC reports some errors (e.g. an unsupported genome) but still exits with status 0;
  check that the output tables exist.
- The `-b BAM` (valley finding) mode needs `bamliquidator`, which is not included.
- Built for `linux/amd64` only: the arm64 build has not been tested.
