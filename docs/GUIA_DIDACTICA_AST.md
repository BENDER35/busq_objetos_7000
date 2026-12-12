# Guía d'aprendizaxe: buscar productos con Python y .NET

**Nivel:** principiante · **Tiempu envaloráu:** 60-90 min · **Llingua:** asturianu (bable)

## Oxetivos d'aprendizaxe

Al rematar vas saber:

1. Entender cómo se recueyen datos públicos de tiendes de forma responsable.
2. Executar el buscador en mou de demostración y tamién na web.
3. Filtrar resultaos pol preciu, la marca y la categoría.
4. Esportar y ller ficheros JSON, CSV y HTML.
5. Amestar una tienda nueva al catálogu.
6. Compilar y usar la versión .NET en Windows.
7. Comprobar l'espeyu GitHub ↔ GitLab y entender qué ye una publicación (*release*).

## Lleición 1 · El problema

Cada tienda amuesa los sos productos d'una manera distinta. La mayoría inclúi datos estructuraos `schema.org` nún bloque asina:

```html
<script type="application/ld+json">
  {"@type":"Product","name":"Smart TV LG 55","brand":{"name":"LG"},
   "category":"Electrónica","offers":{"price":"449,00","priceCurrency":"EUR"}}
</script>
```

El programa llee primero esi bloque y guarda **toos** los productos de la páxina, seya cual seya la so categoría. Si nun ta, busca enllaces con un preciu cerca. Dempués **normaliza**:

| Datu | Entrada | Salida |
| --- | --- | --- |
| Preciu | `1.299,00 €` | `1299.0` |
| Marca | `{"name":"LG"}` | `LG` |
| Categoría | `Electrónica` | `Electrónica` |

> Actividá: abre la web d'una tienda, clic derechu → «Ver códigu fonte» y busca `application/ld+json`.

## Lleición 2 · Primer executamientu (sin rede)

El mou `--demo` usa 17 exemplos variaos que yá vienen incluyíos. Ye ideal pa aprender sin internet:

```bash
python3 python/buscar_objetos.py --demo
```

La tabla ta ordenada del preciu más baxu al más altu. Aparecen 16 tiendes.

**Pregunta:** ¿por qué la primer fila ye Amazon.es? **Respuesta:** porque `24.90` ye'l preciu más baxu (un llibru).

## Lleición 3 · Filtros

```bash
python3 python/buscar_objetos.py --demo --min-precio 50 --max-precio 200
python3 python/buscar_objetos.py --demo --marca samsung
python3 python/buscar_objetos.py --demo --categoria hogar
python3 python/buscar_objetos.py --demo --tiendas carrefour,lidl,amazon_es
python3 python/buscar_objetos.py --demo --limite 3
```

Los filtros de marca y categoría nun distingue tildes nin mayúscules: `samsung` atopa `Samsung` y `hogar` atopa `Hogar`.

**Exerciciu 1:** busca productos de `Hogar` que cuesten menos de 100 €.
<details><summary>Solución</summary>

```bash
python3 python/buscar_objetos.py --demo --categoria hogar --max-precio 100
```
</details>

## Lleición 4 · Esportar resultaos

```bash
python3 python/buscar_objetos.py --demo --json --csv --html --salida mis_ofertas
```

Créense `mis_ofertas.json`, `mis_ofertas.csv` y `mis_ofertas.html`. Ábrelos con un editor de testu o una fueya de cálculu.

Cada rexistru tien: `tienda_id`, `tienda`, `titulo`, `url`, `precio`, `moneda`, `marca`, `categoria`, `fuente`.

**Exerciciu 2:** calcula'l preciu mediu de los resultaos de la demostración.
<details><summary>Solución</summary>

```bash
python3 -c "import json; d=json.load(open('mis_ofertas.json')); print(sum(x['precio'] for x in d)/len(d))"
```
</details>

## Lleición 5 · Busca real y ampliación del catálogu

```bash
python3 python/buscar_objetos.py --listar-tiendas
python3 python/buscar_objetos.py -q "zapatillas" --tiendas carrefour,lidl --delay 2 --csv
```

`-q` elixe qué páxina de resultaos se pide, pero **nun filtra** los productos atopaos: si la páxina publica 40 productos, recuéyense los 40. Pa ver el catálogu completu usa `--limite 0` (el valor por defectu).

Si una tienda amuesa `[aviso] ... 403`, el sitiu bloqueó la petición. Nun intentes saltar esa proteición: aumenta `--delay`, anueva la URL o dexesa fuera.

Pa amestar una tienda, edita `python/buscar_objetos.py`:

```python
Tienda("mi_tienda", "La mio tienda", "supermercáu", "ES", "EUR",
       "https://www.mitienda.es/buscar?texto={q}")
```

y amesta l'entrada correspondiente en `dotnet/Program.cs` (`new("mi_tienda", ...)`).

## Lleición 6 · La versión .NET en Windows

1. Instala'l [.NET 10 SDK](https://dotnet.microsoft.com/download).
2. Abre PowerShell na carpeta del proyeutu.
3. Compila y executa:

```powershell
dotnet build dotnet/BuscadorObjetos.csproj -c Release
dotnet run --project dotnet/BuscadorObjetos.csproj -c Release -- --demo --json
```

El proyeutu **nun usa paquetes NuGet esternos**: namás `System.Text.Json`, `HttpClient` y espresiones regulares del runtime. Por eso compila sin rede.

**Exerciciu 3:** executa la versión .NET con `--max-precio 300 --csv` y compara'l númberu de resultaos con Python. Tienen de coincidir.

## Lleición 7 · Espeyu y publicación

- GitHub → GitLab: GitHub Actions usa'l secretu `GLAB_TOKEN`.
- GitLab → GitHub: GitLab CI usa la variable enmascarada `GH_TOKEN`.
- Un *push* con refs idénticos nun fai nada (*no-op*), asina que l'espeyu nun entra nún bucle.
- Si les dos copies diverxen, gana la última sincronización. Trabaya siempre en GitHub como fonte principal.

Comprueba l'espeyu:

```bash
python3 scripts/verificar_mirror.py --prueba
```

Esti script crea una etiqueta `mirror-gh-...` en GitHub, espera a qu'apaeza en GitLab, fai lo contrario y borra les etiquetes de prueba. `main` nun se toca.

Pa crear el ZIP de la publicación: `python3 scripts/empaquetar.py --version 1.0.0`.

## Vocabulariu

| Términu | Significáu |
| --- | --- |
| HTML | Llingua pa amosar páxines web |
| JSON-LD | Datos estructuraos metíos nel HTML |
| scraping | Llectura automática de páxines públiques |
| robots.txt | Ficheru que diz qué pue ller un robot |
| deduplicación | Quitar resultaos repetidos |
| espeyu (*mirror*) | Copia automática d'un repositoriu n'otra plataforma |
| publicación (*release*) | Versión publicada con ficheros pa descargar |

## Fallos frecuentes

- **`python3: nun s'atopa`** → usa `python` en Windows.
- **`[aviso] 403/429`** → la tienda llinda l'accesu; aumenta `--delay` o escartala.
- **`dotnet: nun s'atopa`** → instala'l SDK y reinicia la terminal.
- **L'espeyu nun sincroniza** → comprueba que los tokens tienen permisos d'escritura y que les CI tán actives.

---

Lleutu siguiente: [README](../README.md) · [Guía n'español](GUIA_DIDACTICA_ES.md) · [English tutorial](TUTORIAL_EN.md)
