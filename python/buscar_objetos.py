#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Buscador genérico de productos en supermercados, hipermercados y tiendas online.

Extrae TODOS los productos que publican las páginas de resultados (schema.org
JSON-LD, con fallback de texto), sin limitarlos a una categoría concreta.

Uso rápido:
    python3 python/buscar_objetos.py --demo --json --csv
    python3 python/buscar_objetos.py -q "zapatillas" --max-precio 100 --csv

Solo usa la biblioteca estándar. Consulta páginas públicas, respeta robots.txt
y aplica un retardo entre tiendas. No elude captchas ni accesos de pago.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.0.0"
USER_AGENT = f"busq-objetos/{VERSION} (+https://github.com/BENDER35/busq_objetos_7000)"


@dataclass(frozen=True)
class Tienda:
    id: str
    nombre: str
    tipo: str
    pais: str
    moneda: str
    plantilla: str


# Catálogo ampliable. Si una URL cambia, edita este registro (o pasa --tiendas
# para trabajar solo con algunas). No se usan credenciales ni APIs privadas.
TIENDAS: tuple[Tienda, ...] = (
    Tienda("carrefour", "Carrefour", "hipermercado", "ES", "EUR", "https://www.carrefour.es/supermercado/buscar/?q={q}"),
    Tienda("hipercor", "Hipercor", "hipermercado", "ES", "EUR", "https://www.hipercor.es/buscar/?q={q}"),
    Tienda("elcorteingles", "El Corte Inglés", "grandes almacenes", "ES", "EUR", "https://www.elcorteingles.es/buscar/?q={q}"),
    Tienda("alcampo", "Alcampo", "hipermercado", "ES", "EUR", "https://www.alcampo.es/buscar/?query={q}"),
    Tienda("eroski", "Eroski", "supermercado", "ES", "EUR", "https://www.eroski.es/buscar/?q={q}"),
    Tienda("dia", "DIA", "supermercado", "ES", "EUR", "https://www.dia.es/buscar?q={q}"),
    Tienda("lidl", "Lidl", "supermercado", "ES", "EUR", "https://www.lidl.es/es/buscar.htm?keyword={q}"),
    Tienda("aldi", "Aldi", "supermercado", "ES", "EUR", "https://www.aldi.es/buscar.html?query={q}"),
    Tienda("mediamarkt", "MediaMarkt", "tienda especializada", "ES", "EUR", "https://www.mediamarkt.es/es/search.html?query={q}"),
    Tienda("fnac", "Fnac", "tienda especializada", "ES", "EUR", "https://www.fnac.es/ResultadosBusqueda?dpt=&s={q}"),
    Tienda("worten", "Worten", "tienda especializada", "ES", "EUR", "https://www.worten.es/buscar?term={q}"),
    Tienda("pccomponentes", "PCComponentes", "tienda especializada", "ES", "EUR", "https://www.pccomponentes.com/buscar?query={q}"),
    Tienda("amazon_es", "Amazon.es", "tienda online", "ES", "EUR", "https://www.amazon.es/s?k={q}"),
    Tienda("aliexpress", "AliExpress ES", "tienda online", "ES", "EUR", "https://es.aliexpress.com/w/wholesale-{q}.html"),
    Tienda("ebay_es", "eBay ES", "tienda online", "ES", "EUR", "https://www.ebay.es/sch/i.html?_nkw={q}"),
    Tienda("ikea_es", "IKEA ES", "grandes almacenes", "ES", "EUR", "https://www.ikea.com/es/es/search/?q={q}"),
)


@dataclass
class Resultado:
    tienda_id: str
    tienda: str
    titulo: str
    url: str
    precio: float | None
    moneda: str
    marca: str | None = None
    categoria: str | None = None
    fuente: str = "html"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# Productos variados para probar sin red (17 ejemplos, una por tienda + extra).
DEMO: tuple[dict[str, Any], ...] = (
    {"tienda_id": "carrefour", "titulo": "Nevera Samsung RB37 200 L No Frost", "precio": 429.90, "marca": "Samsung", "categoria": "Electrodomésticos"},
    {"tienda_id": "carrefour", "titulo": "Zapatillas Nike Air Max 90 talla 42", "precio": 119.00, "marca": "Nike", "categoria": "Moda"},
    {"tienda_id": "hipercor", "titulo": "Smart TV LG 55 pulgadas 4K UHD", "precio": 549.00, "marca": "LG", "categoria": "Electrónica"},
    {"tienda_id": "elcorteingles", "titulo": "Portátil Lenovo IdeaPad 15.6 16 GB", "precio": 699.00, "marca": "Lenovo", "categoria": "Informática"},
    {"tienda_id": "alcampo", "titulo": "Cafetera DeLonghi Dedica Acero", "precio": 189.00, "marca": "DeLonghi", "categoria": "Hogar"},
    {"tienda_id": "eroski", "titulo": "Auriculares Sony WH-1000XM5", "precio": 299.00, "marca": "Sony", "categoria": "Electrónica"},
    {"tienda_id": "dia", "titulo": "Silla de escritorio plegable madera", "precio": 79.00, "marca": None, "categoria": "Hogar"},
    {"tienda_id": "lidl", "titulo": "Bicicleta eléctrica urbana 250 W", "precio": 999.00, "marca": "Silverback", "categoria": "Deporte"},
    {"tienda_id": "aldi", "titulo": "Freidora de aire 5.5 L digital", "precio": 99.00, "marca": "Amica", "categoria": "Hogar"},
    {"tienda_id": "mediamarkt", "titulo": "Teléfono móvil Samsung Galaxy S25 256 GB", "precio": 899.00, "marca": "Samsung", "categoria": "Telefonía"},
    {"tienda_id": "fnac", "titulo": "Cámara Fujifilm X-T30 II", "precio": 849.00, "marca": "Fujifilm", "categoria": "Fotografía"},
    {"tienda_id": "worten", "titulo": "Aspiradora Dyson V12 Detect Slim", "precio": 599.00, "marca": "Dyson", "categoria": "Hogar"},
    {"tienda_id": "pccomponentes", "titulo": "Teclado mecánico Logitech G Pro X", "precio": 129.00, "marca": "Logitech", "categoria": "Informática"},
    {"tienda_id": "amazon_es", "titulo": "Libro El Quijote edición ilustrada", "precio": 24.90, "marca": None, "categoria": "Libros"},
    {"tienda_id": "aliexpress", "titulo": "Reloj inteligente Xiaomi Redmi Watch", "precio": 49.00, "marca": "Xiaomi", "categoria": "Electrónica"},
    {"tienda_id": "ebay_es", "titulo": "Guitarra acústica Yamaha F310 reacondicionada", "precio": 89.00, "marca": "Yamaha", "categoria": "Música"},
    {"tienda_id": "ikea_es", "titulo": "Estantería KALLAX 4 compartimentos", "precio": 69.00, "marca": "IKEA", "categoria": "Hogar"},
)


def normalizar_texto(texto: str) -> str:
    """Quita tildes y espacios raros para comparar títulos, marcas y categorías."""
    descompuesto = unicodedata.normalize("NFKD", texto or "")
    ascii_txt = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", ascii_txt).strip().casefold()


def normalizar_precio(texto: Any) -> float | None:
    """Convierte '1.299,00 €', '1299.00 EUR' o '299,90' a float."""
    if texto is None:
        return None
    if isinstance(texto, (int, float)):
        return float(texto)
    limpio = str(texto).replace("\xa0", " ").strip()
    limpio = re.sub(r"(?i)(eur|euros?|€)", "", limpio)
    limpio = re.sub(r"[^0-9.,]", "", limpio)
    if not limpio:
        return None
    tiene_punto, tiene_coma = "." in limpio, "," in limpio
    if tiene_punto and tiene_coma:
        separador_decimal = "," if limpio.rfind(",") > limpio.rfind(".") else "."
        limpio = limpio.replace("." if separador_decimal == "," else ",", "")
        limpio = limpio.replace(separador_decimal, ".")
    elif tiene_coma:
        partes = limpio.split(",")
        limpio = (limpio.replace(",", "") if len(partes[-1]) != 2 else ".".join(partes))
    elif tiene_punto:
        partes = limpio.split(".")
        limpio = (limpio.replace(".", "") if len(partes[-1]) != 2 else ".".join(partes))
    try:
        return round(float(limpio), 2)
    except ValueError:
        return None


class _JsonLdCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.bloques: list[str] = []
        self._activo = False
        self._tampon: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script" and "ld+json" in dict(attrs).get("type", "").lower():
            self._activo = True
            self._tampon = []

    def handle_data(self, data: str) -> None:
        if self._activo:
            self._tampon.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._activo:
            self.bloques.append("".join(self._tampon))
            self._activo = False


def _iterar_dicts(nodo: Any) -> Iterable[dict[str, Any]]:
    if isinstance(nodo, dict):
        yield nodo
        for valor in nodo.values():
            yield from _iterar_dicts(valor)
    elif isinstance(nodo, list):
        for valor in nodo:
            yield from _iterar_dicts(valor)


def _es_producto(diccionario: dict[str, Any]) -> bool:
    tipos = diccionario.get("@type", "")
    tipos = tipos if isinstance(tipos, list) else [tipos]
    if any(str(t).lower() in {"product", "productgroup"} for t in tipos):
        return True
    return "name" in diccionario and "offers" in diccionario


def _url_de(valor: Any) -> str:
    if isinstance(valor, dict):
        return str(valor.get("url") or valor.get("@id") or "")
    return str(valor or "")


def _nombre_de(valor: Any) -> str | None:
    if isinstance(valor, dict):
        nombre = valor.get("name") or valor.get("title")
        return str(nombre) if nombre else None
    return str(valor) if valor else None


def resultados_jsonld(html: str, tienda: Tienda) -> list[Resultado]:
    """Devuelve todos los Product/ProductGroup de todos los bloques JSON-LD."""
    colector = _JsonLdCollector()
    colector.feed(html)
    resultados: list[Resultado] = []
    for bloque in colector.bloques:
        try:
            datos = json.loads(bloque)
        except (json.JSONDecodeError, TypeError):
            continue
        for objeto in _iterar_dicts(datos):
            if not _es_producto(objeto):
                continue
            titulo = str(objeto.get("name") or objeto.get("title") or "").strip()
            if not titulo:
                continue
            ofertas = objeto.get("offers") or []
            ofertas = ofertas if isinstance(ofertas, list) else [ofertas]
            oferta = ofertas[0] if ofertas and isinstance(ofertas[0], dict) else {}
            precio = normalizar_precio(oferta.get("price") or oferta.get("lowPrice") or oferta.get("priceSpecification"))
            if isinstance(oferta.get("priceSpecification"), dict):
                precio = normalizar_precio(oferta["priceSpecification"].get("price")) or precio
            resultados.append(
                Resultado(
                    tienda_id=tienda.id,
                    tienda=tienda.nombre,
                    titulo=re.sub(r"\s+", " ", titulo),
                    url=_url_de(objeto.get("url") or oferta.get("url")),
                    precio=precio,
                    moneda=str(oferta.get("priceCurrency") or tienda.moneda),
                    marca=_nombre_de(objeto.get("brand")),
                    categoria=_nombre_de(objeto.get("category")),
                    fuente="json-ld",
                )
            )
    return resultados


ANCLA_RE = re.compile(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
ETIQUETA_RE = re.compile(r"<[^>]+>")
PRECIO_RE = re.compile(r"(?<!\w)\d{1,3}(?:[.\s]\d{3})*(?:[.,]\d{2})|\d+[.,]\d{2}")
HREF_NO_PRODUCTO_RE = re.compile(r"^(?:#|javascript:|mailto:|tel:)", re.I)


def resultados_texto(html: str, tienda: Tienda, limite: int = 100) -> list[Resultado]:
    """Fallback sin dependencias: cualquier enlace con título y un precio cerca."""
    resultados: list[Resultado] = []
    for coincidencia in ANCLA_RE.finditer(html):
        if len(resultados) >= limite:
            break
        href, texto_crudo = coincidencia.group(1), coincidencia.group(2)
        if HREF_NO_PRODUCTO_RE.match(href.strip()):
            continue
        titulo = re.sub(r"\s+", " ", ETIQUETA_RE.sub(" ", texto_crudo)).strip()
        if len(titulo) < 12:
            continue
        contexto = html[coincidencia.end() : coincidencia.end() + 1600]
        precio_coincidencia = PRECIO_RE.search(contexto)
        if not precio_coincidencia:
            continue
        url = urllib.parse.urljoin(f"https://{tienda.plantilla.split('/')[2]}", href)
        url = url.split("#")[0]
        resultados.append(
            Resultado(
                tienda_id=tienda.id,
                tienda=tienda.nombre,
                titulo=titulo[:180],
                url=url,
                precio=normalizar_precio(precio_coincidencia.group(0)),
                moneda=tienda.moneda,
                fuente="texto",
            )
        )
    return resultados


class RobotsCache:
    """Cache por dominio; si robots.txt no existe o falla, se permite el acceso."""

    def __init__(self, user_agent: str, timeout: float) -> None:
        self.user_agent = user_agent
        self.timeout = timeout
        self._caché: dict[str, Any] = {}

    def permitido(self, url: str) -> bool:
        from urllib.robotparser import RobotFileParser

        partes = urllib.parse.urlparse(url)
        base = f"{partes.scheme}://{partes.netloc}"
        if base not in self._caché:
            analizador: Any = None
            try:
                peticion = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": self.user_agent})
                with urllib.request.urlopen(peticion, timeout=min(self.timeout, 5.0)) as respuesta:
                    lineas = respuesta.read().decode("utf-8", "ignore").splitlines()
                analizador = RobotFileParser()
                analizador.parse(lineas)
            except Exception:
                analizador = None
            self._caché[base] = analizador
        analizador = self._caché[base]
        return True if analizador is None else analizador.can_fetch(self.user_agent, url)


def descargar(url: str, timeout: float, user_agent: str) -> str:
    peticion = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent, "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"},
    )
    with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
        datos = respuesta.read()
        codificacion = respuesta.headers.get_content_charset() or "utf-8"
    return datos.decode(codificacion, "ignore")


def resultados_demo() -> list[Resultado]:
    por_id = {t.id: t for t in TIENDAS}
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    resultados = []
    for dato in DEMO:
        tienda = por_id[dato["tienda_id"]]
        resultados.append(
            Resultado(
                tienda_id=tienda.id,
                tienda=tienda.nombre,
                titulo=dato["titulo"],
                url=f"https://ejemplo.local/{tienda.id}/{urllib.parse.quote(dato['titulo'])}?fecha={ahora}",
                precio=dato["precio"],
                moneda=tienda.moneda,
                marca=dato["marca"],
                categoria=dato["categoria"],
                fuente="demo",
            )
        )
    return resultados


def buscar(
    tiendas: Iterable[Tienda],
    consulta: str,
    timeout: float,
    delay: float,
    user_agent: str,
    respetar_robots: bool,
    verbose: bool,
) -> list[Resultado]:
    resultados: list[Resultado] = []
    robots = RobotsCache(user_agent, timeout) if respetar_robots else None
    for indice, tienda in enumerate(tiendas):
        if indice and delay > 0:
            time.sleep(delay)
        url = tienda.plantilla.format(q=urllib.parse.quote_plus(consulta))
        try:
            if robots and not robots.permitido(url):
                print(f"[omitida] {tienda.nombre}: robots.txt no permite la búsqueda", file=sys.stderr)
                continue
            html = descargar(url, timeout, user_agent)
            encontrados = resultados_jsonld(html, tienda) or resultados_texto(html, tienda)
            print(f"[ok] {tienda.nombre}: {len(encontrados)} resultados", file=sys.stderr if verbose else sys.stderr)
            resultados.extend(encontrados)
        except Exception as error:  # una tienda caída no detiene el resto
            print(f"[aviso] {tienda.nombre}: {type(error).__name__}: {error}", file=sys.stderr)
    return resultados


def clave_deduplicacion(resultado: Resultado) -> str:
    url = re.sub(r"[?&](utm_\w+|ref|fbclid|gclid|spm)=[^&]*", "", resultado.url).rstrip("/?&")
    if url and "ejemplo.local" not in url:
        return normalizar_texto(url)
    return normalizar_texto(f"{resultado.tienda_id}|{resultado.titulo}|{resultado.precio}")


def filtrar_y_ordenar(
    resultados: Iterable[Resultado],
    max_precio: float | None = None,
    min_precio: float | None = None,
    marca: str | None = None,
    categoria: str | None = None,
    limite: int | None = None,
) -> list[Resultado]:
    vistos: set[str] = set()
    filtrados: list[Resultado] = []
    marca_norm = normalizar_texto(marca) if marca else None
    categoria_norm = normalizar_texto(categoria) if categoria else None
    for resultado in resultados:
        clave = clave_deduplicacion(resultado)
        if clave in vistos:
            continue
        if max_precio is not None and (resultado.precio is None or resultado.precio > max_precio):
            continue
        if min_precio is not None and (resultado.precio is None or resultado.precio < min_precio):
            continue
        if marca_norm and marca_norm not in normalizar_texto(f"{resultado.marca or ''} {resultado.titulo}"):
            continue
        if categoria_norm and categoria_norm not in normalizar_texto(f"{resultado.categoria or ''} {resultado.titulo}"):
            continue
        vistos.add(clave)
        filtrados.append(resultado)
    filtrados.sort(key=lambda r: (r.precio is None, r.precio or 0.0, r.titulo))
    return filtrados[:limite] if limite else filtrados


def guardar(resultados: list[Resultado], args: argparse.Namespace) -> None:
    destino = Path(args.salida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    datos = [r.to_dict() for r in resultados]
    campos = list(datos[0].keys()) if datos else list(Resultado.__dataclass_fields__)
    if args.json:
        ruta = destino.with_suffix(".json") if destino.suffix else destino.with_name(destino.name + ".json")
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Guardado: {ruta}", file=sys.stderr)
    if args.csv:
        ruta = destino.with_suffix(".csv") if destino.suffix else destino.with_name(destino.name + ".csv")
        with ruta.open("w", encoding="utf-8", newline="") as manejador:
            escritor = csv.DictWriter(manejador, fieldnames=campos)
            escritor.writeheader()
            escritor.writerows(datos)
        print(f"Guardado: {ruta}", file=sys.stderr)
    if args.html:
        ruta = destino.with_suffix(".html") if destino.suffix else destino.with_name(destino.name + ".html")
        filas = "".join(
            "<tr>" + "".join(f"<td>{html_escape(str(valor or ''))}</td>" for valor in fila.values()) + "</tr>"
            for fila in datos
        )
        cabecera = "".join(f"<th>{campo}</th>" for campo in campos)
        ruta.write_text(
            "<!doctype html><html lang='es'><meta charset='utf-8'><title>Productos</title>"
            f"<style>body{{font-family:system-ui}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:6px}}</style>"
            f"<h1>Resultados de productos</h1><table><thead><tr>{cabecera}</tr></thead><tbody>{filas}</tbody></table></html>",
            encoding="utf-8",
        )
        print(f"Guardado: {ruta}", file=sys.stderr)


def html_escape(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def imprimir_tabla(resultados: list[Resultado]) -> None:
    if not resultados:
        print("Sin resultados. Prueba con --demo o revisa los filtros.")
        return
    print(f"{'TIENDA':<18} {'PRECIO':>10} {'MARCA':<14} {'CATEGORÍA':<16} TÍTULO")
    print("-" * 110)
    for resultado in resultados:
        precio = f"{resultado.precio:.2f} {resultado.moneda}" if resultado.precio is not None else "s/precio"
        print(
            f"{resultado.tienda[:18]:<18} {precio:>10} {(resultado.marca or '-')[:14]:<14} "
            f"{(resultado.categoria or '-')[:16]:<16} {resultado.titulo[:52]}"
        )


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"Busca productos en tiendas, supermercados e hipermercados (v{VERSION}).",
        epilog="Ejemplo: python3 buscar_objetos.py -q 'zapatillas' --max-precio 100 --csv --salida ofertas",
    )
    parser.add_argument("-q", "--query", default="producto", help="texto a buscar (por defecto: producto)")
    parser.add_argument("--tiendas", default="", help="ids separados por comas; por defecto todas")
    parser.add_argument("--listar-tiendas", action="store_true", help="muestra el catálogo y sale")
    parser.add_argument("--max-precio", type=float, help="precio máximo")
    parser.add_argument("--min-precio", type=float, help="precio mínimo")
    parser.add_argument("--marca", help="filtra por marca (subcadena)")
    parser.add_argument("--categoria", help="filtra por categoría (subcadena)")
    parser.add_argument("--limite", type=int, default=0, help="número máximo de resultados (0 = sin límite)")
    parser.add_argument("--demo", action="store_true", help="usa datos de ejemplo, sin red")
    parser.add_argument("--json", action="store_true", help="exporta a JSON")
    parser.add_argument("--csv", action="store_true", help="exporta a CSV")
    parser.add_argument("--html", action="store_true", help="exporta a HTML")
    parser.add_argument("--salida", default="resultados", help="prefijo/ruta de los archivos de salida")
    parser.add_argument("--timeout", type=float, default=15.0, help="segundos de espera por petición")
    parser.add_argument("--delay", type=float, default=1.0, help="segundos entre tiendas")
    parser.add_argument("--no-robots", action="store_true", help="no consultar robots.txt (usa con responsabilidad)")
    parser.add_argument("--user-agent", default=USER_AGENT, help="User-Agent personalizado")
    parser.add_argument("-v", "--verbose", action="store_true", help="más información por tienda")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    if args.listar_tiendas:
        print(f"{'ID':<16} {'TIENDA':<20} {'TIPO':<20} {'PAÍS':<5} URL")
        print("-" * 110)
        for tienda in TIENDAS:
            print(f"{tienda.id:<16} {tienda.nombre:<20} {tienda.tipo:<20} {tienda.pais:<5} {tienda.plantilla}")
        return 0

    ids = {elemento.strip() for elemento in args.tiendas.split(",") if elemento.strip()}
    seleccionadas = tuple(t for t in TIENDAS if not ids or t.id in ids)
    desconocidas = ids - {t.id for t in seleccionadas}
    if desconocidas:
        print(f"Aviso: ids desconocidos: {', '.join(sorted(desconocidas))}. Usa --listar-tiendas.", file=sys.stderr)
    if ids and not seleccionadas:
        print("Error: ninguna tienda válida seleccionada.", file=sys.stderr)
        return 2

    if args.demo:
        resultados = resultados_demo()
        if ids:
            resultados = [r for r in resultados if r.tienda_id in ids]
    else:
        resultados = buscar(
            seleccionadas,
            args.query,
            args.timeout,
            args.delay,
            args.user_agent,
            not args.no_robots,
            args.verbose,
        )

    resultados = filtrar_y_ordenar(
        resultados,
        max_precio=args.max_precio,
        min_precio=args.min_precio,
        marca=args.marca,
        categoria=args.categoria,
        limite=args.limite or None,
    )
    print(f"{len(resultados)} resultados", file=sys.stderr)
    guardar(resultados, args)
    imprimir_tabla(resultados)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
