# Neuropathy Tracker – Dataanalyse

Python-kode til bachelorprojektet "Neuropathy Tracker – Evaluering af
selvundersøgelse af perifer neuropati i hjemmet", DTU, 2026.

## Filer

- `analyse.py`: Databehandling og analyse af studiedata.
- `graf_gennemfoerelse.py`: Figur over gennemførelsen af undersøgelsesforløbet.
- `graf_udvikling.py`: Figur over udviklingen i overensstemmelse mellem test og retest.

## Data

Data er indsamlet gennem Copenhagen Research Platform (CARP).
De indsamlede studiedata er ikke inkluderet i dette repository.

Data indlæses fra mappen
`CARP_data_29_11_2026`.

## Kørsel af kode

Koden kræver Python 3 og Matplotlib.

Installation af Matplotlib:

```bash
python3 -m pip install matplotlib
```

Kørsel af analyse og grafer:

```bash
python3 analyse.py
python3 graf_gennemfoerelse.py
python3 graf_udvikling.py
```

Figurerne gemmes i `results/grafer` som PDF- og PNG-filer.