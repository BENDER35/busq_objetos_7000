# Mirror Status
- GitHub: https://github.com/BENDER35/busq_objetos_7000
- GitLab: https://gitlab.com/BENDER_5000/busq_objetos_7000

This project is mirrored between GitHub and GitLab for backup and accessibility.


Buscador **genérico de productos** en tiendas, supermercados e hipermercados, con dos implementaciones equivalentes:

- **Python** (biblioteca estándar, sin dependencias) → [`python/buscar_objetos.py`](python/buscar_objetos.py)
- **.NET / C#** (net10.0, sin paquetes NuGet externos) → [`dotnet/`](dotnet/)

Ambas consultan páginas públicas, extraen **todos los productos** que publican esas páginas desde `schema.org/JSON-LD` (con fallback de texto), deduplican, filtran y exportan a **JSON, CSV y HTML**. Incluyen modo `--demo` para funcionar sin red.

> A diferencia de `busq_lavadoras_7000`, aquí no hay filtro por palabra clave en la extracción: `-q` elige qué página de resultados se consulta, pero se conservan todos los `Product`/`ProductGroup` encontrados.

Repositorio: **GitHub** <https://github.com/BENDER35/busq_objetos_7000> · espejo en **GitLab** <https://gitlab.com/BENDER_5000/busq_objetos_7000>

> **Alcance realista:** "todas las tiendas" es un objetivo abierto. El catálogo incluye 16 cadenas de España (hipermercados, supermercados, grandes almacenes y tiendas online) y está diseñado para ampliarse en una línea. No se pueden garantizar webs que cambian de maquetación, exigen login o bloquean bots; esos casos se notifican como aviso y no detienen la búsqueda.

## 🚀 Inicio rápido

### Python

```bash
python3 python/buscar_objetos.py --demo --json --csv --html --salida ofertas
python3 python/buscar_objetos.py -q "zapatillas" --max-precio 100 --min-precio 30 --categoria moda --csv
python3 python/buscar_objetos.py --listar-tiendas
python3 python/buscar_objetos.py --tiendas carrefour,lidl,amazon_es -q producto --csv
python3 -m unittest discover -s python -v
```

### .NET (Windows, Linux o macOS)

```powershell
dotnet build dotnet/BuscadorObjetos.csproj -c Release
dotnet run --project dotnet/BuscadorObjetos.csproj -c Release -- --demo --json --csv
dotnet run --project dotnet/BuscadorObjetos.csproj -c Release -- -q "zapatillas" --max-precio 100 --html
dotnet run --project dotnet/BuscadorObjetos.csproj -c Release -- --listar-tiendas
```

En Windows también puedes ejecutar el binario generado:

```powershell
.\dotnet\bin\Release\net10.0\buscar-objetos.exe --demo --json
```

Requiere [.NET 10 SDK](https://dotnet.microsoft.com/download). Si tienes otra versión, cambia `<TargetFramework>` en `dotnet/BuscadorObjetos.csproj`.

## ⚙️ Opciones (iguales en Python y .NET)

| Opción | Descripción |
| --- | --- |
| `-q, --query TEXTO` | Texto a buscar (por defecto `producto`) |
| `--tiendas IDS` | Ids separados por comas; por defecto todas |
| `--listar-tiendas` | Muestra el catálogo y termina |
| `--max-precio N` | Precio máximo |
| `--min-precio N` | Precio mínimo |
| `--marca TEXTO` | Filtro por marca (subcadena, sin distinción de tildes) |
| `--categoria TEXTO` | Filtro por categoría (subcadena) |
| `--limite N` | Máximo de resultados (`0` = sin límite, por defecto) |
| `--demo` | Datos de ejemplo sin acceso a la red |
| `--json / --csv / --html` | Exportar archivos (se pueden combinar) |
| `--salida RUTA` | Prefijo de los archivos de salida |
| `--timeout N`, `--delay N` | Segundos por petición y entre tiendas |
| `--no-robots` | No consultar `robots.txt` (desaconsejado) |
| `--user-agent UA` | Identificador del cliente HTTP |
| `-v, --verbose` | Información adicional por tienda |

**Salida por defecto:** tabla ordenada por precio en la terminal; los archivos se escriben solo si se piden las opciones de exportación.

Cada resultado contiene: `tienda_id`, `tienda`, `titulo`, `url`, `precio`, `moneda`, `marca`, `categoria`, `fuente`.

## 🧩 Catálogo de tiendas

`carrefour`, `hipercor`, `elcorteingles`, `alcampo`, `eroski`, `dia`, `lidl`, `aldi`, `mediamarkt`, `fnac`, `worten`, `pccomponentes`, `amazon_es`, `aliexpress`, `ebay_es`, `ikea_es`.

Para añadir otra tienda, agrega una entrada en `TIENDAS` (Python) y en `Catalogo` (C#) con la plantilla de URL que contenga `{q}`. Ejemplo:

```python
Tienda("mi_tienda", "Mi Tienda", "supermercado", "ES", "EUR",
       "https://www.mitienda.es/buscar?texto={q}")
```

Si la web publica `Product` de schema.org, la extracción funciona sola; si no, se usa el fallback de texto (cualquier enlace con un precio cerca).

## 🛡️ Uso responsable

- Se consultan **páginas públicas** sin credenciales, sin eludir captchas ni bloqueos.
- Se respeta `robots.txt` por defecto y se aplica un retardo entre tiendas.
- Los precios son orientativos y pueden estar desactualizados: **verifícalos en la tienda antes de comprar**.
- No se almacenan datos personales ni se realizan compras.

## 🔁 Espejo bidireccional automático

| Dirección | Mecanismo | Configuración |
| --- | --- | --- |
| GitHub → GitLab | GitHub Actions | Secreto `GLAB_TOKEN` (token de GitLab con permiso `write_repository`) |
| GitLab → GitHub | GitLab CI | Variable enmascarada `GH_TOKEN` (token de GitHub con permiso `repo`) |

Cada lado clona `--mirror` y envía `refs/heads/*` y `refs/tags/*` al otro. Cuando los refs ya coinciden, `git push` no produce cambios y **no se genera un nuevo evento**, por lo que no hay bucle infinito. Si alguien modifica ambas copias, gana la última sincronización (*last-write-wins*): evita editar directamente en GitLab; usa GitHub como fuente principal.

Verificación local (necesita `gh` y `glab` autenticados):

```bash
python3 scripts/verificar_mirror.py                 # compara el SHA de main
python3 scripts/verificar_mirror.py --prueba        # crea un tag en cada lado y comprueba la réplica
```

Para rotar tokens: actualiza el secreto/variable y vuelve a ejecutar la verificación.

## 📦 Release

```bash
python3 scripts/empaquetar.py --version 1.0.0
gh release create v1.0.0 release/busq_objetos_7000_v1.0.0.zip \
  --title "v1.0.0" --generate-notes
```

El ZIP incluye código Python, proyecto .NET, documentación, CI y el script de verificación, SIN `bin/`, `obj/` ni `__pycache__`.

## 📚 Documentación didáctica

- Español → [`docs/GUIA_DIDACTICA_ES.md`](docs/GUIA_DIDACTICA_ES.md)
- English → [`docs/TUTORIAL_EN.md`](docs/TUTORIAL_EN.md)
- Bable/asturianu → [`docs/GUIA_DIDACTICA_AST.md`](docs/GUIA_DIDACTICA_AST.md)

## 🧪 Pruebas

```bash
python3 -m unittest discover -s python -v
dotnet build dotnet/BuscadorObjetos.csproj -c Release
```

## 📄 Licencia

MIT — ver [`LICENSE`](LICENSE).


## Uso en Windows

- **WSL2 (recomendado):** `wsl --install`, después abre Ubuntu y ejecuta los scripts `.sh` como en Linux.
- **PowerShell nativo:** los scripts de espejo tienen versión `.ps1` en `scripts/`:

```powershell
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\scripts\mirror-to-gitlab.ps1
$env:GH_TOKEN = "tu-token-de-github"
.\scripts\mirror-to-github.ps1
```

- Si el script principal solo existe en Bash, ejecútalo desde WSL o Git Bash.


## Uso en Android

- **Termux (recomendado):** instala Termux desde F-Droid y ejecuta `pkg update && pkg install git openssh`; después clona el repositorio con `git clone <url>`.
- **Scripts de espejo para Termux:** están en `scripts/` con el sufijo `.termux.sh`:

```bash
export GITLAB_TOKEN="tu-token-de-gitlab"
./scripts/mirror-to-gitlab.termux.sh
export GH_TOKEN="tu-token-de-github"
./scripts/mirror-to-github.termux.sh
```

- Los scripts `.sh` originales también funcionan en Termux. Si alguna herramienta requiere escritorio, usa `proot-distro install ubuntu`.


## Versión Windows (.NET)

El espejo también está implementado en C#/.NET 10 en `dotnet/MirrorNet`:

```powershell
cd dotnet\MirrorNet
dotnet publish -c Release -r win-x64 --self-contained false
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=gitlab
$env:GH_TOKEN = "tu-token-de-github"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=github
```

Los repositorios de destino ya vienen configurados en `mirror.json`; también puedes indicarlos con `--repo=owner/name.git`.

<!-- PLATAFORMAS:INICIO -->
## Plataformas: Windows · Android (APK) · Termux y espejo GitHub <-> GitLab

| Plataforma | Versión en este repo | Uso |
|---|---|---|
| Linux | Programa principal del repo (`dotnet/BuscadorObjetos.csproj`) | Ejecuta el programa como indica el README principal |
| Windows | `windows/busq-objetos-7000.cmd` / `windows/busq-objetos-7000.ps1`, o el proyecto .NET: `dotnet/BuscadorObjetos.csproj` | `powershell -ExecutionPolicy Bypass -File windows\busq-objetos-7000.ps1 --list` · `windows\busq-objetos-7000.cmd` |
| Android (APK) | `android/busq-objetos-7000.apk` (WebView + puente a Termux) | Instala el APK y pulsa «Ejecutar en Termux» (requiere Termux de F-Droid) |
| Termux | `termux/busq-objetos-7000.sh` | `bash termux/busq-objetos-7000.sh --install` · `bash termux/busq-objetos-7000.sh --list` · `bash termux/busq-objetos-7000.sh --run 1` |

- **Espejo bidireccional automático:** GitHub: https://github.com/BENDER35/busq_objetos_7000 · GitLab: https://gitlab.com/BENDER_5000/busq_objetos_7000
- GitLab → GitHub: *push mirror* nativo de GitLab (Settings → Repository → Mirroring) + respaldo `mirror-pull-gitlab.yml`.
- GitHub → GitLab: workflow `mirror-to-gitlab.yml` + `scripts/mirror.sh --to gitlab` (sin `--force`; si diverge, avisa).
- Verificar sin escribir: `bash scripts/mirror.sh --to gitlab --verify` y `bash scripts/mirror.sh --to github --verify`.
- Detalle completo y comandos de compilación: [`PLATAFORMAS.md`](PLATAFORMAS.md).
<!-- PLATAFORMAS:FIN -->

---

## Versión para Linux de bajos recursos / equipos antiguos (release aparte)

Se publica una release separada **`v2026.12.20-lowres`** pensada para equipos con pocos recursos o hardware antiguo.

### Artefactos (según el proyecto)
- `*-linux-portable.zip` / `.tar.gz`: paquete portable para Linux (scripts/JAR/binarios incluidos cuando aplica).
- `*_all.deb` / `*_amd64.deb`: paquete Debian/Ubuntu.
- `*-windows-x64.zip`: ejecutable/paquete para Windows x64 (cuando aplica).
- `*-linux-x64.zip`, `*-linux-arm64.zip`, `*-linux-armhf.zip`: binarios Linux (cuando aplica).
- `*.jar`: ejecutable Java (requiere JRE 8+), opción ligera para equipos antiguos.

### Recomendaciones para equipos antiguos / bajos recursos
- Preferir el binario/script/ JAR más simple (menor RAM/CPU).
- En Linux usar `.deb` o el paquete portable `.tar.gz`.
- Evitar modos con historial completo o ejecución paralela masiva; usar opciones de límite cuando existan.
- No requiere GPU ni servicios en segundo plano.
