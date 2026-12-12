# Tutorial: searching products with Python and .NET

**Level:** beginner · **Estimated time:** 60-90 min · **Language:** English

## Learning objectives

By the end you will be able to:

1. Understand how public product data is collected responsibly from many shops.
2. Run the searcher in demo mode and against the live web.
3. Filter results by price range, brand and category.
4. Export and read JSON/CSV/HTML files.
5. Add a new shop to the catalogue.
6. Build and run the .NET version on Windows.
7. Verify the GitHub ↔ GitLab mirror and understand a release.

## Lesson 1 · The problem

Every shop renders products differently. Most include structured `schema.org` data:

```html
<script type="application/ld+json">
  {"@type":"Product","name":"Smart TV LG 55","brand":{"name":"LG"},
   "category":"Electronics","offers":{"price":"449,00","priceCurrency":"EUR"}}
</script>
```

The script reads those blocks first and keeps **every** product on the page, whatever its category. If they are missing, it falls back to any link with a nearby price. Then it **normalises** values:

| Field | Input | Output |
| --- | --- | --- |
| Price | `1.299,00 €` | `1299.0` |
| Brand | `{"name":"LG"}` | `LG` |
| Category | `Electronics` | `Electronics` |

> Activity: open a shop, right-click → "View page source" and search for `application/ld+json`.

## Lesson 2 · First run (offline)

`--demo` uses 17 varied built-in examples, so you can learn without internet access:

```bash
python3 python/buscar_objetos.py --demo
```

The table is sorted from cheapest to most expensive. Sixteen shops appear.

**Question:** why is Amazon.es first? Answer: `24.90` is the lowest price (a book).

## Lesson 3 · Filters

```bash
python3 python/buscar_objetos.py --demo --min-precio 50 --max-precio 200
python3 python/buscar_objetos.py --demo --marca samsung
python3 python/buscar_objetos.py --demo --categoria hogar
python3 python/buscar_objetos.py --demo --tiendas carrefour,lidl,amazon_es
python3 python/buscar_objetos.py --demo --limite 3
```

Brand and category matching ignores accents and letter case: `samsung` matches `Samsung`; `hogar` matches `Hogar`.

**Exercise 1:** find `Hogar` (home) products costing less than €100.
<details><summary>Solution</summary>

```bash
python3 python/buscar_objetos.py --demo --categoria hogar --max-precio 100
```
</details>

## Lesson 4 · Exporting results

```bash
python3 python/buscar_objetos.py --demo --json --csv --html --salida my_offers
```

You get `my_offers.json`, `my_offers.csv` and `my_offers.html`. Open them in an editor or spreadsheet.

```bash
python3 -c "import json; d=json.load(open('my_offers.json')); print(len(d), d[0]['titulo'])"
```

Each record has: `tienda_id`, `tienda`, `titulo`, `url`, `precio`, `moneda`, `marca`, `categoria`, `fuente`.

**Exercise 2:** compute the average price of the demo results.
<details><summary>Solution</summary>

```bash
python3 -c "import json; d=json.load(open('my_offers.json')); print(sum(x['precio'] for x in d)/len(d))"
```
</details>

## Lesson 5 · Live search and extending the catalogue

```bash
python3 python/buscar_objetos.py --listar-tiendas
python3 python/buscar_objetos.py -q "zapatillas" --tiendas carrefour,lidl --delay 2 --csv
```

`-q` chooses which results page is requested, but it does **not filter** the products found: if the page publishes 40 products, all 40 are collected. Use `--limite 0` (the default) for the full catalogue.

If a shop prints `[aviso] ... 403`, the site blocked the request. Do not try to bypass that protection: increase `--delay`, update the URL, or drop the shop.

To add a shop, edit `python/buscar_objetos.py`:

```python
Tienda("my_shop", "My Shop", "supermarket", "ES", "EUR",
       "https://www.myshop.es/search?text={q}")
```

and add the equivalent entry in `dotnet/Program.cs` (`new("my_shop", ...)`).

## Lesson 6 · The .NET version on Windows

1. Install the [.NET 10 SDK](https://dotnet.microsoft.com/download).
2. Open PowerShell in the project folder.
3. Build and run:

```powershell
dotnet build dotnet/BuscadorObjetos.csproj -c Release
dotnet run --project dotnet/BuscadorObjetos.csproj -c Release -- --demo --json
```

The project uses **no external NuGet packages**: only `System.Text.Json`, `HttpClient` and regular expressions from the runtime, so it builds offline.

**Exercise 3:** run the .NET version with `--max-precio 300 --csv` and compare the number of results with Python. They should match.

## Lesson 7 · Mirror and release

- GitHub → GitLab: GitHub Actions uses the `GLAB_TOKEN` secret.
- GitLab → GitHub: GitLab CI uses the masked `GH_TOKEN` variable.
- Pushing identical refs is a *no-op*, so the mirror cannot loop forever.
- If both copies diverge, the last sync wins. Treat GitHub as the source of truth.

Check the mirror:

```bash
python3 scripts/verificar_mirror.py --prueba
```

The script creates a `mirror-gh-...` tag on GitHub, waits for it in GitLab, does the reverse, and deletes the test tags. `main` is untouched.

Build the release ZIP with `python3 scripts/empaquetar.py --version 1.0.0`.

## Glossary

| Term | Meaning |
| --- | --- |
| HTML | Markup language used to render web pages |
| JSON-LD | Structured data embedded in HTML |
| scraping | Automated reading of public web pages |
| robots.txt | File declaring what a crawler may read |
| deduplication | Removing repeated results |
| mirror / mirroring | Automatic copy of a repo on another platform |
| release | Published version with downloadable assets |

## Troubleshooting

- **`python3: not found`** → use `python` on Windows.
- **`[aviso] 403/429`** → the shop rate-limits you; raise `--delay` or exclude it.
- **`dotnet: not found`** → install the SDK and restart the terminal.
- **Mirror out of sync** → check that both tokens have write access and that CI is enabled.

---

Next: [README](../README.md) · [Guía en español](GUIA_DIDACTICA_ES.md) · [Guía n'asturianu](GUIA_DIDACTICA_AST.md)
