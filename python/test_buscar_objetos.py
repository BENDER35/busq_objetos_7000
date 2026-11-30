#!/usr/bin/env python3
"""Pruebas unitarias sin red: python3 -m unittest discover -s python -v"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import buscar_objetos as bo  # noqa: E402


class TestBuscador(unittest.TestCase):
    def test_normalizar_precio(self):
        casos = {
            "1.299,00 €": 1299.0,
            "1299.00 EUR": 1299.0,
            "299,90": 299.90,
            "1,299.00": 1299.0,
            "449": 449.0,
            "gratis": None,
            None: None,
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(bo.normalizar_precio(texto), esperado)

    def test_normalizar_texto(self):
        self.assertEqual(bo.normalizar_texto("  Cámara Fotográfica  "), "camara fotografica")
        self.assertEqual(bo.normalizar_texto("Electrodomésticos"), "electrodomesticos")

    def test_json_ld(self):
        html = """
        <html><body><script type="application/ld+json">
        {"@type":"ItemList","itemListElement":[
          {"@type":"Product","name":"Smart TV LG 55","url":"https://tienda.es/a",
           "brand":{"name":"LG"},"category":"Electrónica",
           "offers":{"price":"429,00","priceCurrency":"EUR"}},
          {"@type":"Product","name":"Zapatillas Nike Air","url":"https://tienda.es/b",
           "category":"Moda","offers":{"price":"599.00","priceCurrency":"EUR"}},
          {"@type":"Product","name":"Silla oficina","url":"https://tienda.es/c"}
        ]}
        </script></body></html>
        """
        tienda = next(t for t in bo.TIENDAS if t.id == "carrefour")
        resultados = bo.resultados_jsonld(html, tienda)
        self.assertEqual(len(resultados), 3)
        self.assertEqual(resultados[0].precio, 429.0)
        self.assertEqual(resultados[0].marca, "LG")
        self.assertEqual(resultados[0].categoria, "Electrónica")
        self.assertEqual(resultados[1].titulo, "Zapatillas Nike Air")
        self.assertIsNone(resultados[2].precio)
        self.assertTrue(all(r.fuente == "json-ld" for r in resultados))

    def test_fallback_texto(self):
        html = (
            '<a href="/p/zapatillas-nike-air">Zapatillas Nike Air Max 90</a> <span>119,00 €</span>'
            '<a href="#top">Volver arriba</a><a href="/p/silla-oficina">Silla de oficina madera</a> <b>79,00</b>'
        )
        tienda = next(t for t in bo.TIENDAS if t.id == "carrefour")
        resultados = bo.resultados_texto(html, tienda)
        self.assertEqual(len(resultados), 2)
        self.assertEqual([r.precio for r in resultados], [119.0, 79.0])
        self.assertTrue(resultados[0].url.startswith("https://www.carrefour.es/"))
        self.assertTrue(all(r.fuente == "texto" for r in resultados))

    def test_filtros_y_deduplicacion(self):
        resultados = bo.resultados_demo()
        caros = bo.filtrar_y_ordenar(resultados, min_precio=500, categoria="electronica")
        self.assertTrue(caros)
        self.assertTrue(all(r.precio >= 500 for r in caros))
        self.assertEqual([r.precio for r in caros], sorted(r.precio for r in caros))
        duplicados = [resultados[0], resultados[0], resultados[1]]
        self.assertEqual(len(bo.filtrar_y_ordenar(duplicados, limite=0)), 2)

    def test_demo_y_cli(self):
        self.assertEqual(len(bo.resultados_demo()), len(bo.DEMO))
        with tempfile.TemporaryDirectory() as temporal:
            destino = Path(temporal) / "ofertas"
            codigo = bo.main(["--demo", "--json", "--csv", "--html", "--salida", str(destino)])
            self.assertEqual(codigo, 0)
            datos = json.loads(Path(str(destino) + ".json").read_text(encoding="utf-8"))
            self.assertEqual(len(datos), len(bo.DEMO))
            self.assertTrue(Path(str(destino) + ".csv").exists())
            self.assertTrue(Path(str(destino) + ".html").exists())
            self.assertEqual(list(datos[0]), [
                "tienda_id", "tienda", "titulo", "url", "precio", "moneda", "marca", "categoria", "fuente",
            ])

    def test_listar_tiendas(self):
        with tempfile.TemporaryDirectory() as temporal:
            self.assertEqual(bo.main(["--listar-tiendas"]), 0)
            self.assertTrue(any("carrefour" in t.id for t in bo.TIENDAS))
            self.assertEqual(bo.main(["--tiendas", "no-existe", "--demo"]), 2)


if __name__ == "__main__":
    unittest.main()
