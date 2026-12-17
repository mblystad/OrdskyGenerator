# OrdskyGenerator

Lag en ordsky fra en offentlig nettside. Appen filtrerer vanlige norske og
engelske ord, støtter egne ekskluderinger og eksporterer ordfrekvenser til Excel.

## Kjør lokalt

Med Python 3.12 (testet versjon):

```sh
git clone https://github.com/mblystad/OrdskyGenerator.git
cd OrdskyGenerator
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Åpne <http://127.0.0.1:5000>. Velg **Prøv med eksempeltekst** for å generere et
bilde og en Excel-fil uten å hente en nettside. Ingen ekstra ordlister trenger
å lastes ned. Bootstrap-stilen kan kreve nett; selve eksempelet trenger det ikke.

For vanlig bruk: lim inn adressen til en offentlig HTML-side og velg
**Generer Ordsky**. Sider som krever innlogging eller bygger teksten med
JavaScript kan gi lite eller ingen tekst. Filene lagres lokalt i
`static/wordclouds/` og `uploads/`. Appen er laget for lokal bruk, ikke
for offentlig hosting.

Kjør testene med `python -m unittest discover -s tests -v`.
