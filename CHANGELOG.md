# Changelog

## v1.0.0 (2026-11-30)

- Buscador Python sin dependencias con 16 tiendas (supermercados, hipermercados y tiendas online).
- Extracción de **todos** los productos de `schema.org` (JSON-LD) con fallback de texto genérico.
- Deduplicación y filtros de precio mínimo/máximo, marca y categoría; sin límite de resultados por defecto.
- Exportación a JSON, CSV y HTML; modo `--demo` con 17 productos variados y sin red.
- Implementación equivalente en .NET 10 (C#) sin paquetes NuGet externos.
- Documentación didáctica en español, inglés y asturianu (bable).
- CI de pruebas en GitHub Actions y GitLab CI.
- Espejo automático bidireccional GitHub ↔ GitLab y script de verificación.
- ZIP de release generado por `scripts/empaquetar.py`.
