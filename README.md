
# Cabinet Stomatologic

Microsistem pentru gestionarea unui cabinet stomatologic construit cu Flask și SQLite.

## Cerințe

- Python 3.8+ (recomandat 3.10+)
- `py` launcher pe Windows (opțional, util pentru crearea venv)

## Pași pentru rulare locală (Windows PowerShell)

1. Deschide PowerShell și navighează la folderul proiectului:

```powershell
cd "c:\Users\Cornaschi Cosmin\Desktop\s\Cabinet_Stomatologic"
```

2. Creează un mediu virtual `venv` (dacă nu există deja):

```powershell
py -3 -m venv venv
```

3. Activează mediul virtual (PowerShell):

```powershell
.\venv\Scripts\Activate.ps1
```

4. Actualizează `pip` și instalează dependențele:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

5. Pornește aplicația:

```powershell
python app.py
```

6. Deschide browserul la:

```
http://localhost:5000
```

### Alternativ: fără activare (folosind Python din `venv` direct)

```powershell
cd "c:\Users\Cornaschi Cosmin\Desktop\s\Cabinet_Stomatologic"
.\venv\Scripts\python.exe app.py
```

## Ce face aplicația la pornire
- Creează baza de date SQLite `cabinet_stomatologic.db` (dacă nu există)
- Populează baza cu date demo (servicii, pacienți, stoc, disponibilități, cereri)

## Note
- Dacă nu ai instalat Python, descarcă-l de la https://www.python.org/downloads/ și asigură-te că adaugi `py`/`python` în PATH.
- Fișiere importante: `app.py`, `models.py`, `requirements.txt`, folderul `templates` și `static`.

--
Actualizat: comenzi pentru crearea venv și rulare în PowerShell

